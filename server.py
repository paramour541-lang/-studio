"""Private STROYKIT Audience Graph dashboard.

All app and data endpoints require HTTP Basic authentication.
Supabase credentials remain server-side.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from supabase_adapter import Supabase, configuration_status
from live_research import LiveResearch
from profile_strategy import build_profile_strategy
from video_analytics import normalize_rows, summarize, validate_change_proposal
from content_studio import catalog as studio_catalog, clean_idea, scenario_drafts, validate_stage, STAGES, next_stage, factual_analysis
from problem_bank import seed_problems, summarize_bank
from autonomous_editor import preview as autopilot_preview, eligible as autopilot_eligible, idea_from_problem, full_preproduction
from revision_engine import plan_revision, build_revision, MODES as REVISION_MODES
from content_standard import catalog as qa_catalog, inspect_project as qa_inspect
from video_analyzer import analyze as video_analyze, capabilities as video_capabilities
from strategy_constructor import compose as compose_strategy, OPERATIONS as STRATEGY_OPERATIONS
from preproduction_contract import build_package as assemble_preproduction
from preproduction_workflow import construct as run_preproduction
import base64, binascii, hmac, json, os, re, uuid, urllib.parse, urllib.error

MAX_BODY = 30_500_000  # optional MP4 Base64 + up to 8 JPEGs; authorized endpoint only.

class Handler(BaseHTTPRequestHandler):
    def respond(self, data, status=200, content_type='application/json; charset=utf-8', extra_headers=None):
        if isinstance(data, (dict, list)):
            data = json.dumps(data, ensure_ascii=False).encode('utf-8')
        elif isinstance(data, str):
            data = data.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store, private')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        csp="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
        if urllib.parse.urlsplit(self.path).path=='/studio/video-analyzer':
            csp+='; img-src data:; media-src blob:'  # only this page needs client-side local MP4 decoding
        self.send_header('Content-Security-Policy',csp)
        for key, val in (extra_headers or {}).items(): self.send_header(key, val)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        if self.command != 'HEAD': self.wfile.write(data)

    def send_json(self, obj, status=200): self.respond(obj, status)

    def authenticate(self):
        username=os.environ.get('DASHBOARD_USER','stroykit'); password=os.environ.get('DASHBOARD_PASSWORD','')
        if not password or len(password)<20:
            self.send_json({'error':'Dashboard authentication is not configured'},503); return False
        header=self.headers.get('Authorization',''); authorized=False
        if header.startswith('Basic ') and len(header)<1024:
            try:
                decoded=base64.b64decode(header[6:].strip(),validate=True).decode('utf-8')
                supplied_user,supplied_password=decoded.split(':',1)
                authorized=hmac.compare_digest(supplied_user,username) and hmac.compare_digest(supplied_password,password)
            except (ValueError,UnicodeDecodeError,binascii.Error): pass
        if not authorized:
            self.respond({'error':'Authentication required'},401,extra_headers={'WWW-Authenticate':'Basic realm="STROYKIT Audience Graph", charset="UTF-8"'})
        return authorized

    def read_payload(self):
        length=int(self.headers.get('Content-Length','0'))
        if length<=0 or length>MAX_BODY: raise ValueError('invalid length')
        payload=json.loads(self.rfile.read(length))
        if not isinstance(payload,dict): raise ValueError('invalid object')
        return payload

    def do_HEAD(self):
        path=urllib.parse.urlsplit(self.path).path
        if path in ('/healthz','/'): return self.respond(b'',200,'text/plain; charset=utf-8')
        if not self.authenticate(): return
        return self.send_json({'error':'not found'},404)

    def do_GET(self):
        path=urllib.parse.urlsplit(self.path).path
        if path=='/healthz': return self.send_json({'status':'ok'})
        if not self.authenticate(): return
        if path=='/studio':
            data=Path(__file__).with_name('studio.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/production':
            data=Path(__file__).with_name('production.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/analytics':
            data=Path(__file__).with_name('analytics.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/problems':
            data=Path(__file__).with_name('problems.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/autopilot':
            data=Path(__file__).with_name('autopilot.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/strategy':
            data=Path(__file__).with_name('strategy.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/revise':
            data=Path(__file__).with_name('revise.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/qa':
            data=Path(__file__).with_name('qa.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/video-analyzer':
            data=Path(__file__).with_name('video_review.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        if path=='/studio/api/problem-bank/seed-preview':
            rows=seed_problems()
            return self.send_json({'items':rows, **summarize_bank(rows), 'note':'Это редакционные кандидаты из матрицы, не подтверждённые факты о покупателях.'})
        if path=='/studio/api/catalog': return self.send_json(studio_catalog())
        if path=='/studio/api/content-standard': return self.send_json(qa_catalog())
        if path=='/studio/api/strategy/operations': return self.send_json({'operations':[{'id':i,'name':name} for i,name in STRATEGY_OPERATIONS], 'workflow_focus':os.environ.get('STROYKIT_WORKFLOW_FOCUS','preproduction')})
        if path=='/studio/api/video-analyzer/capabilities': return self.send_json(video_capabilities())
        if path=='/studio/api/storage-diagnostic':
            # Authenticated, read-only, no credentials or private rows returned.
            try:
                db=Supabase()
            except (ValueError, KeyError) as exc:
                return self.send_json({'status':'configuration_error','hint':'Проверьте SUPABASE_URL и SUPABASE_SERVICE_ROLE_KEY. Переменные должны содержать значения, а не только названия.'})
            results={}
            for table in ('studio_projects','studio_problem_bank'):
                try:
                    db.request(table, {'select':'id','limit':1})
                    results[table]='accessible'
                except urllib.error.HTTPError as error:
                    code=error.code
                    results[table]=('not_found_or_migration' if code in (404,406)
                                    else 'authorization_error' if code in (401,403)
                                    else 'http_'+str(code))
                except Exception:
                    results[table]='connection_error'
            good=all(x=='accessible' for x in results.values())
            return self.send_json({'status':'ok' if good else 'requires_attention',
              'tables':results,
              'hint':'Если таблица не найдена — проверьте SQL миграции в правильном проекте Supabase. При ошибке авторизации сверьте серверный ключ и URL. Видеоанализ без проекта доступен отдельно.'})

        if path=='/':
            data=Path(__file__).with_name('index.html').read_bytes()
            return self.respond(data,content_type='text/html; charset=utf-8')
        try:
            db=Supabase()
            if path=='/studio/api/projects':
                rows=db.all('studio_projects',limit=400)
                return self.send_json({'projects':rows,'count':len(rows)})
            detail_pre=re.fullmatch(r'/studio/api/preproduction/([0-9a-fA-F-]{36})',path)
            if detail_pre:
                project_id=detail_pre.group(1)
                rows=db.request('studio_projects',{'id':'eq.'+project_id,'select':'*','limit':1}) or []
                if not rows:return self.send_json({'error':'Проект не найден'},404)
                events=db.request('studio_events',{'project_id':'eq.'+project_id,
                    'select':'event_type,summary,snapshot,created_at','order':'created_at.desc',
                    'limit':100}) or []
                package=next((e.get('snapshot') for e in events if e.get('event_type')=='preproduction_package_created'),None)
                return self.send_json({'project':rows[0],'package':package,
                    'feedback':[e for e in events if e.get('event_type')=='preproduction_revision_requested']})
            qa_match=re.fullmatch(r'/studio/api/projects/([0-9a-fA-F-]{36})/qa',path)
            if qa_match:
                rows=db.request('studio_projects',{'id':'eq.'+qa_match.group(1),'select':'*','limit':1}) or []
                if not rows:return self.send_json({'error':'Проект не найден'},404)
                return self.send_json(qa_inspect(rows[0]))
            if path=='/studio/api/problem-bank':
                rows=db.all('studio_problem_bank',limit=2000)
                if not rows:
                    initial=seed_problems()
                    db.add('studio_problem_bank',initial)
                    rows=db.all('studio_problem_bank',limit=2000)
                return self.send_json({'items':rows, **summarize_bank(rows)})
            if path=='/studio/api/autopilot/preview':
                problems=seed_problems()
                try:
                    stored=db.all('studio_problem_bank',limit=2000)
                    if stored: problems=stored
                except Exception:
                    self.log_error('Problem bank unavailable; using source-linked seed candidates for preview')
                projects=db.all('studio_projects',limit=1000)
                return self.send_json(autopilot_preview(problems,projects,limit=3))
            detail=re.fullmatch(r'/studio/api/projects/([0-9a-fA-F-]{36})',path)
            if detail:
                rows=db.request('studio_projects',{'id':'eq.'+detail.group(1),'select':'*','limit':1}) or []
                if not rows:return self.send_json({'error':'Проект не найден'},404)
                events=db.request('studio_events',{'project_id':'eq.'+detail.group(1),'select':'*','order':'created_at.desc','limit':100}) or []
                return self.send_json({'project':rows[0],'events':events})
            metric_match=re.fullmatch(r'/studio/api/projects/([0-9a-fA-F-]{36})/metrics',path)
            if metric_match:
                rows=db.all('video_metrics',limit=2000)
                return self.send_json(factual_analysis(rows,metric_match.group(1)))
            if path in ('/trait-catalog','/graph','/storage-status'):
                data=db.graph(); live=LiveResearch(data)
                if path=='/trait-catalog': return self.send_json(live.catalog())
                if path=='/graph': return self.send_json(data)
                return self.send_json({'mode':'supabase','nodes':len(data['nodes']),'edges':len(data['edges']),'recommendations':'live'})
            if path=='/video-metrics':
                rows=db.all('video_metrics',limit=2000)
                return self.send_json({'records':len(rows),'items':rows,'summary':summarize(rows)})
            if path=='/change-proposals':
                rows=db.all('rule_change_proposals',limit=500)
                return self.send_json({'records':len(rows),'items':rows})
            return self.send_json({'error':'not found'},404)
        except Exception:
            self.log_error('Supabase read failed (details suppressed)')
            return self.send_json({'error':'Supabase unavailable or migration is not installed'},503)

    def do_POST(self):
        if not self.authenticate(): return
        path=urllib.parse.urlsplit(self.path).path
        try: payload=self.read_payload()
        except (ValueError,UnicodeDecodeError,json.JSONDecodeError): return self.send_json({'error':'invalid request'},400)
        if path=='/studio/api/revisions/preview':
            source_id=payload.get('source_id')
            if not isinstance(source_id,str) or not re.fullmatch(r'[0-9a-fA-F-]{36}',source_id):
                return self.send_json({'error':'Выберите исходный проект Content Studio'},400)
            try:
                db=Supabase()
                rows=db.request('studio_projects',{'id':'eq.'+source_id,'select':'*','limit':1}) or []
                if not rows:return self.send_json({'error':'Исходный проект не найден'},404)
                try: metrics=db.all('video_metrics',limit=2000)
                except Exception: metrics=[]
                qa_events=db.request('studio_events',{'project_id':'eq.'+source_id,'event_type':'eq.video_qa_report','select':'snapshot','order':'created_at.desc','limit':1}) or []
                last_qa=(qa_events[0].get('snapshot') if qa_events else None)
                return self.send_json(plan_revision(rows[0],metrics,last_qa))
            except ValueError as exc:return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Revision preview failed (details suppressed)')
                return self.send_json({'error':'Не удалось подготовить варианты переработки'},503)
        if path=='/studio/api/revisions/create':
            source_id=payload.get('source_id');mode=payload.get('mode')
            if not isinstance(source_id,str) or not re.fullmatch(r'[0-9a-fA-F-]{36}',source_id) or mode not in REVISION_MODES:
                return self.send_json({'error':'Укажите проект и режим переработки'},400)
            try:
                db=Supabase()
                rows=db.request('studio_projects',{'id':'eq.'+source_id,'select':'*','limit':1}) or []
                if not rows:return self.send_json({'error':'Исходный проект не найден'},404)
                original=rows[0]
                idea,pre=build_revision(original,mode)
                # Reuse an existing unfinished revision; never overwrite the original.
                children=db.request('studio_projects',{'parent_project_id':'eq.'+source_id,'select':'*','limit':200}) or []
                prior=next((x for x in children if x.get('title')==idea['title'] and x.get('stage')=='preproduction'),None)
                if prior:return self.send_json({'project':prior,'reused':True,'note':'Уже существует черновик этого варианта.'})
                project_id=str(uuid.uuid4())
                row={'id':project_id,'title':idea['title'],'product_id':idea['product_id'],
                     'pain_code':idea['pain_code'],'problem':idea['problem'],
                     'portrait_refs':idea['portrait_refs'],'stage':'preproduction',
                     'idea':idea,'preproduction':pre,'production':{},'publication':{},'analysis':{},
                     'parent_project_id':original['id'],'cycle':int(original.get('cycle') or 1)+1}
                db.add('studio_projects',[row])
                db.add('studio_events',[{'id':str(uuid.uuid4()),'project_id':project_id,
                    'event_type':'revision_draft','stage':'preproduction',
                    'summary':'Черновик переработки создан без изменений оригинала. Требуется просмотр MP4 и утверждение.',
                    'snapshot':{'source_id':source_id,'mode':mode,'approved':False}}])
                return self.send_json({'project':row,'reused':False,
                    'note':'Новый проект связан с оригиналом; исходный ролик и данные не изменены.'},201)
            except ValueError as exc:return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Revision creation failed (details suppressed)')
                return self.send_json({'error':'Не удалось сохранить отдельную версию переработки'},503)
        if path=='/studio/api/video-analyzer/analyze':
            # No video, transcript, credentials or frames are stored in the database.
            if payload.get('approved_paid_analysis') is not True:
                return self.send_json({'error':'Подтвердите платный анализ видео'},400)
            project_id=payload.get('project_id')
            project={}
            if project_id not in ('',None):
                if not isinstance(project_id,str) or not re.fullmatch(r'[0-9a-fA-F-]{36}',project_id):
                    return self.send_json({'error':'Неверный ID проекта'},400)
                try:
                    db=Supabase()
                    items=db.request('studio_projects',{'id':'eq.'+project_id,'select':'*','limit':1}) or []
                    if not items:return self.send_json({'error':'Проект не найден'},404)
                    project=items[0]
                except Exception:
                    self.log_error('Video analyzer project load failed')
                    return self.send_json({'error':'Не удалось получить контекст проекта'},503)
            try:
                result=video_analyze(payload,project)
                if project:
                    # Only save the structured QA verdict, not source video, frames or speech.
                    try:
                        summary={'rubric':result.get('rubric'),'frames_analyzed':result.get('frames_analyzed',[]),
                          'audio_status':result.get('audio_status'),'summary':result.get('summary','')[:1200],
                          'next_fixes':result.get('next_fixes',[])[:20],
                          'criterion_statuses':{c['id']:c['status'] for c in result.get('qa',{}).get('criteria',[]) if 'id' in c and 'status' in c}}
                        Supabase().add('studio_events',[{'id':str(uuid.uuid4()),
                          'project_id':project['id'],'event_type':'video_qa_report',
                          'stage':'production','summary':'Отчёт видеоанализатора v0.3; выводы по выборке кадров, не полный QA.',
                          'snapshot':summary}])
                        result['saved_to_project']=True
                    except Exception:
                        self.log_error('Video QA report persistence failed (details suppressed)')
                        result['saved_to_project']=False
                return self.send_json(result)
            except ValueError as exc:
                return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Video analyzer provider call failed (details suppressed)')
                return self.send_json({'error':'Видеоанализ не завершён: проверьте настройки API, лимиты и размер видео.'},503)
        if path=='/studio/api/strategy/compose':
            try:
                requested=payload.get('problem_id')
                if not isinstance(requested,str) or not re.fullmatch(r'PB[0-9]{3,8}',requested):
                    return self.send_json({'error':'Выберите проблему из Банка проблем'},400)
                rows=[]
                try:
                    db=Supabase()
                    rows=db.request('studio_problem_bank',{'id':'eq.'+requested,'select':'*','limit':1}) or []
                except Exception:
                    self.log_error('Strategy read fallback to editorial seed (details suppressed)')
                if not rows:
                    rows=[p for p in seed_problems() if p.get('id')==requested]
                if not rows:return self.send_json({'error':'Проблема не найдена'},404)
                strategy=compose_strategy(rows[0])
                strategy['preproduction_package']=assemble_preproduction(strategy)
                return self.send_json(strategy)
            except ValueError as exc:
                return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Strategy constructor failed (details suppressed)')
                return self.send_json({'error':'Не удалось сформировать предпродакшн'},503)
        if path=='/studio/api/preproduction/generate':
            try:
                db=Supabase()
                bank=db.all('studio_problem_bank',limit=2000)
                if not bank:
                    # Only seed candidates, never describe them as verified observations.
                    db.add('studio_problem_bank',seed_problems())
                    bank=db.all('studio_problem_bank',limit=2000)
                projects=db.all('studio_projects',limit=1000)
                output=run_preproduction(bank,projects)
                if not output.get('available'):
                    return self.send_json(output,409)
                idea=output['idea'];pre=output['preproduction']
                pid=str(uuid.uuid4())
                row={'id':pid,'title':idea['title'],'product_id':idea['product_id'],
                    'pain_code':idea['pain_code'],'problem':idea['problem'],
                    'portrait_refs':idea['portrait_refs'],'stage':'preproduction',
                    'idea':idea,'preproduction':pre,'production':{},'publication':{},'analysis':{}}
                db.add('studio_projects',[row])
                db.add('studio_events',[{'id':str(uuid.uuid4()),'project_id':pid,
                  'event_type':'preproduction_package_created','stage':'preproduction',
                  'summary':'Черновик пакета предпродакшна; технические пробелы не закрыты.',
                  'snapshot':output['package']}])
                return self.send_json({'project_id':pid,'project':row,
                   'package':output['package'],'note':output['note']},201)
            except ValueError as exc:
                return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('One-click preproduction creation failed')
                return self.send_json({'error':'Не удалось сформировать и сохранить предпродакшн'},503)
        if path=='/studio/api/preproduction/approve':
            project_id=payload.get('project_id')
            if not isinstance(project_id,str) or not re.fullmatch(r'[0-9a-fA-F-]{36}',project_id):
                return self.send_json({'error':'Неверный ID проекта'},400)
            try:
                db=Supabase()
                rows=db.request('studio_projects',{'id':'eq.'+project_id,'select':'*','limit':1}) or []
                if not rows:return self.send_json({'error':'Проект не найден'},404)
                project=rows[0]
                if project.get('stage')!='preproduction':
                    return self.send_json({'error':'Проект находится вне предпродакшна'},409)
                events=db.request('studio_events',{'project_id':'eq.'+project_id,'select':'event_type,snapshot',
                    'order':'created_at.desc','limit':100}) or []
                pkg=next((x.get('snapshot') for x in events if x.get('event_type')=='preproduction_package_created'),None)
                if not isinstance(pkg,dict) or not pkg.get('ready_for_approval') or pkg.get('gaps'):
                    return self.send_json({'error':'Пакет ещё не прошёл обязательные проверки. Утверждение заблокировано.'},409)
                if any(x.get('event_type')=='preproduction_revision_requested' and
                       not (x.get('snapshot') or {}).get('resolved') for x in events):
                    return self.send_json({'error':'В проекте остаются неисполненные замечания'},409)
                pre=dict(project.get('preproduction') or {})
                pre['approved']=True
                db.update('studio_projects',{'preproduction':pre},{'id':'eq.'+project_id})
                db.add('studio_events',[{'id':str(uuid.uuid4()),'project_id':project_id,
                    'event_type':'preproduction_approved','stage':'preproduction',
                    'summary':'Предпродакшн утверждён, продакшн не запускался.',
                    'snapshot':{'approved':True,'package_version':pkg.get('version')}}])
                return self.send_json({'approved':True,
                    'note':'Предпродакшн утверждён. Платный продакшн не запускается.'},200)
            except Exception:
                self.log_error('Preproduction approval failed (details suppressed)')
                return self.send_json({'error':'Не удалось сохранить утверждение'},503)
        if path=='/studio/api/preproduction/feedback':
            project_id=payload.get('project_id')
            comment=payload.get('comment')
            if not isinstance(project_id,str) or not re.fullmatch(r'[0-9a-fA-F-]{36}',project_id):
                return self.send_json({'error':'Неверный ID проекта'},400)
            if not isinstance(comment,str) or not comment.strip() or len(comment)>2000:
                return self.send_json({'error':'Укажите конкретную правку, не более 2000 символов'},400)
            try:
                db=Supabase()
                project=db.request('studio_projects',{'id':'eq.'+project_id,'select':'id,stage','limit':1}) or []
                if not project:return self.send_json({'error':'Проект не найден'},404)
                if project[0].get('stage')!='preproduction':
                    return self.send_json({'error':'Доработка доступна только на этапе предпродакшна'},409)
                db.add('studio_events',[{'id':str(uuid.uuid4()),'project_id':project_id,
                    'event_type':'preproduction_revision_requested','stage':'preproduction',
                    'summary':'Запрос на доработку предпродакшна.',
                    'snapshot':{'comment':comment.strip(),'resolved':False}}])
                return self.send_json({'saved':True,
                    'note':'Замечание сохранено в истории проекта. Автоматическая доработка ещё не запущена.'},201)
            except Exception:
                self.log_error('Preproduction feedback persistence failed')
                return self.send_json({'error':'Не удалось сохранить замечание'},503)
        if path=='/studio/api/drafts':
            try:return self.send_json(scenario_drafts(payload.get('idea')))
            except ValueError as exc:return self.send_json({'error':str(exc)},400)
        if path=='/studio/api/autopilot/create':
            try:
                requested=payload.get('problem_ids')
                if requested is not None and (not isinstance(requested,list) or len(requested)>3 or any(not isinstance(i,str) for i in requested)):
                    return self.send_json({'error':'problem_ids: ожидается список до трёх ID'},400)
                db=Supabase()
                problems=seed_problems()
                try:
                    stored=db.all('studio_problem_bank',limit=2000)
                    if stored: problems=stored
                except Exception:
                    self.log_error('Problem bank unavailable; using source-linked seed candidates for portfolio')
                old=db.all('studio_projects',limit=1000)
                pending=[p for p in old if p.get('stage')=='preproduction' and not (p.get('preproduction') or {}).get('approved') and str((p.get('idea') or {}).get('source_note') or '').startswith('Банк проблем ')]
                if pending:
                    return self.send_json({'projects':[{'id':p['id'],'title':p.get('title',''),'stage':p['stage']} for p in pending], 'count':0, 'pending':len(pending), 'note':'Уже есть редакционные пакеты на утверждении; новая партия не создаётся.'},200)
                selected=autopilot_eligible(problems,old,limit=3)
                if requested is not None:
                    selected=[p for p in selected if p['id'] in set(requested)]
                created=[]
                for p in selected:
                    idea=idea_from_problem(p)
                    pre=full_preproduction(p,'bridge')
                    project_id=str(uuid.uuid4())
                    row={'id':project_id,'title':idea['title'],
                         'product_id':idea['product_id'],'pain_code':idea['pain_code'],
                         'problem':idea['problem'],'portrait_refs':idea['portrait_refs'],
                         'stage':'preproduction','idea':idea,'preproduction':pre,
                         'production':{},'publication':{},'analysis':{}}
                    db.add('studio_projects',[row])
                    db.add('studio_events',[{'id':str(uuid.uuid4()),'project_id':project_id,
                        'event_type':'autopilot_draft','stage':'preproduction',
                        'summary':'Автоматический предпродакшн подготовлен. Требуется утверждение до платной генерации.',
                        'snapshot':{'problem_id':p['id'],'direction':'bridge','approved':False}}])
                    created.append({'id':project_id,'title':row['title'],'product_id':row['product_id'],
                        'problem_id':p['id'],'stage':'preproduction','approved':False})
                return self.send_json({'projects':created,'count':len(created),
                    'note':'Сценарные пакеты подготовлены. Оплата и публикация не запускаются.'},201)
            except ValueError as exc:
                return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Autopilot creation failed (details suppressed)')
                return self.send_json({'error':'Не удалось создать портфель. Проверьте миграции Supabase.'},503)
        if path=='/studio/api/problem-bank/seed':
            try:
                db=Supabase()
                existing=db.all('studio_problem_bank',limit=2000)
                existing_ids={r['id'] for r in existing}
                fresh=[r for r in seed_problems() if r['id'] not in existing_ids]
                if fresh: db.add('studio_problem_bank',fresh)
                return self.send_json({'inserted':len(fresh),'existing':len(existing),
                  'count':len(existing)+len(fresh),'status':'seeded',
                  'note':'Добавлены только редакционные кандидаты из матрицы; статус проверки не повышен автоматически.'})
            except Exception:
                self.log_error('Problem bank seed failed (details suppressed)')
                return self.send_json({'error':'Не удалось заполнить банк. Выполните problem_bank_migration.sql в существующем Supabase.'},503)
        if path=='/studio/api/projects':
            try:
                idea=clean_idea(payload.get('idea'))
                project_id=str(uuid.uuid4())
                row={'id':project_id,'title':idea['title'],'product_id':idea['product_id'],
                     'pain_code':idea['pain_code'],'problem':idea['problem'],
                     'portrait_refs':idea['portrait_refs'],'stage':'preproduction',
                     'idea':idea,'preproduction':{},'production':{},'publication':{},'analysis':{}}
                db=Supabase();db.add('studio_projects',[row])
                db.add('studio_events',[{'id':str(uuid.uuid4()),'project_id':project_id,'event_type':'created',
                  'stage':'idea','summary':'Идея создана; портретная матрица не менялась.','snapshot':idea}])
                return self.send_json({'project':row},201)
            except ValueError as exc:return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Studio project creation failed')
                return self.send_json({'error':'Не удалось сохранить проект. Проверьте studio_migration.sql.'},503)
        cycle_match=re.fullmatch(r'/studio/api/projects/([0-9a-fA-F-]{36})/new-cycle',path)
        if cycle_match:
            try:
                db=Supabase();previous=db.request('studio_projects',{'id':'eq.'+cycle_match.group(1),'select':'*','limit':1}) or []
                if not previous:return self.send_json({'error':'Проект не найден'},404)
                last=previous[0]
                if last['stage']!='analysis': return self.send_json({'error':'Сначала завершите цикл анализа'},409)
                idea=clean_idea(payload.get('idea') or last['idea'])
                new_id=str(uuid.uuid4());cycle=int(last.get('cycle') or 1)+1
                row={'id':new_id,'title':idea['title'],'product_id':idea['product_id'],
                  'pain_code':idea['pain_code'],'problem':idea['problem'],
                  'portrait_refs':idea['portrait_refs'],'stage':'preproduction',
                  'idea':idea,'parent_project_id':last['id'],'cycle':cycle}
                db.add('studio_projects',[row])
                db.add('studio_events',[{'id':str(uuid.uuid4()),'project_id':new_id,'event_type':'new_cycle',
                  'stage':'idea','summary':'Новый цикл создан из анализа предыдущего; правила не изменены.',
                  'snapshot':{'previous_project_id':last['id'],'previous_analysis':last.get('analysis') or {}}}])
                return self.send_json({'project':row},201)
            except ValueError as exc:return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Studio cycle creation failed')
                return self.send_json({'error':'Не удалось открыть новый цикл'},503)
        if path=='/profile-strategy':
            try: return self.send_json(build_profile_strategy(payload))
            except ValueError as exc: return self.send_json({'error':str(exc)},400)
        if path=='/video-metrics/import':
            try:
                rows=normalize_rows(payload.get('rows'),payload.get('source_file'))
                db=Supabase(); db.add('video_metrics',rows)
                return self.send_json({'accepted':len(rows),'source':'platform_export_or_api','summary':summarize(rows),'note':'Rows are stored as factual platform snapshots; absent metrics remain null.'},201)
            except ValueError as exc: return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Video metrics import failed')
                return self.send_json({'error':'Could not store metrics. Check that the Supabase analytics migration has been applied.'},503)
        if path=='/change-proposals':
            try:
                proposal=validate_change_proposal(payload)
                proposal['id']=str(uuid.uuid4())
                db=Supabase(); db.add('rule_change_proposals',[proposal])
                return self.send_json({'proposal':proposal,'note':'No constructor rule has changed. User approval is required.'},201)
            except ValueError as exc: return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Change proposal creation failed')
                return self.send_json({'error':'Could not store proposal. Check the Supabase analytics migration.'},503)
        if path in ('/recommend','/retrieve','/quick-recommend'):
            try:
                live=LiveResearch(Supabase().graph())
                if path=='/quick-recommend': result=live.quick_recommend(payload)
                elif path=='/retrieve': result=live.retrieve(payload.get('traits'))
                else: result=live.recommend(payload)
                return self.send_json(result)
            except (TypeError,ValueError): return self.send_json({'error':'invalid request; refresh catalog'},400)
            except Exception:
                self.log_error('Graph recommendation failed')
                return self.send_json({'error':'Supabase unavailable'},503)
        return self.send_json({'error':'not found'},404)

    def do_PATCH(self):
        if not self.authenticate(): return
        path=urllib.parse.urlsplit(self.path).path
        match_studio=re.fullmatch(r'/studio/api/projects/([0-9a-fA-F-]{36})',path)
        if match_studio:
            try:
                db=Supabase();project_id=match_studio.group(1)
                rows=db.request('studio_projects',{'id':'eq.'+project_id,'select':'*','limit':1}) or []
                if not rows:return self.send_json({'error':'Проект не найден'},404)
                project=rows[0];payload=self.read_payload();stage=payload.get('stage')
                if stage not in STAGES:return self.send_json({'error':'Некорректный этап'},400)
                if STAGES.index(stage)>STAGES.index(project['stage']):return self.send_json({'error':'Нельзя пропустить этап цикла'},409)
                value=clean_idea(payload.get('data')) if stage=='idea' else validate_stage(stage,payload.get('data'))
                updates={stage:value,'updated_at':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()}
                if stage=='idea':
                    updates.update(title=value['title'],product_id=value['product_id'],pain_code=value['pain_code'],problem=value['problem'],portrait_refs=value['portrait_refs'])
                if value.get('approved') is True and stage==project['stage']:
                    updates['stage']=next_stage(stage)
                db.update('studio_projects',updates,{'id':'eq.'+project_id})
                db.add('studio_events',[{'id':str(uuid.uuid4()),'project_id':project_id,'event_type':'approved' if value.get('approved') else 'saved',
                  'stage':stage,'summary':'Этап утверждён' if value.get('approved') else 'Черновик этапа сохранён','snapshot':value}])
                return self.send_json({'saved':True,'stage':updates.get('stage',project['stage']),'approved':bool(value.get('approved'))})
            except ValueError as exc:return self.send_json({'error':str(exc)},400)
            except Exception:
                self.log_error('Studio update failed')
                return self.send_json({'error':'Не удалось обновить проект'},503)
        match=re.fullmatch(r'/change-proposals/([0-9a-fA-F-]{36})/(approve|reject)',path)
        if not match: return self.send_json({'error':'not found'},404)
        proposal_id,decision=match.groups()
        try:
            values={'status':'approved_for_implementation' if decision=='approve' else 'rejected'}
            if decision=='approve': values['approved_at']=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()
            rows=Supabase().update('rule_change_proposals',values,{'id':'eq.'+proposal_id})
            return self.send_json({'id':proposal_id,'status':values['status'],'updated':rows})
        except Exception:
            self.log_error('Proposal decision failed')
            return self.send_json({'error':'Could not update proposal. Check migration and proposal ID.'},503)

def smoke_test_strategy():
    # A local, read-only smoke test of every editorial seed; no DB writes or paid calls.
    for item in seed_problems():
        try:
            draft=compose_strategy(item)
            assembled=assemble_preproduction(draft)
            if not assembled.get('sections',{}).get('storyboard',{}).get('shots'):
                raise ValueError('empty storyboard')
        except Exception as exc:
            import traceback
            lines=traceback.extract_tb(exc.__traceback__)
            last=lines[-1] if lines else None
            where=(last.name+':'+str(last.lineno)) if last else 'unknown'
            print('STROYKIT PREPRODUCTION TEST '+str(item['id'])+' ERROR '+type(exc).__name__+' AT '+where,flush=True)
            return
    try:
        tested=0
        with_voice=0
        for item in seed_problems():
            selected=run_preproduction([item],[])
            if not selected.get('available'):
                continue  # Unsupported situations must NOT silently receive a generic product script.
            pkg=selected['package']
            shots=pkg.get('sections',{}).get('storyboard',{}).get('shots',[])
            if not shots or pkg.get('ready_for_approval'):
                raise ValueError('missing storyboard or unsafe approval '+str(item['id']))
            if any(shots[i]['end']>shots[i+1]['start'] for i in range(len(shots)-1)):
                raise ValueError('overlapping shots '+str(item['id']))
            if pkg['sections']['sound'].get('full_text'):
                with_voice+=1
                if pkg['sections']['sound'].get('timing_conflict'):
                    raise ValueError('voice timing error '+str(item['id']))
            tested+=1
        if tested<8 or with_voice<8:
            raise ValueError('insufficient supported problem-specific narration coverage')
        print('STROYKIT ONE-CLICK PREPRODUCTION TEST: '+str(tested)+' drafts, '+str(with_voice)+' narrated variants, no false approvals',flush=True)
    except Exception as exc:
        import traceback
        lines=traceback.extract_tb(exc.__traceback__)
        location=(lines[-1].name+':'+str(lines[-1].lineno)) if lines else 'unknown'
        print('STROYKIT ONE-CLICK PREPRODUCTION TEST ERROR '+type(exc).__name__+' AT '+location,flush=True)
    print('STROYKIT PREPRODUCTION TEST: all source-linked candidates assembled',flush=True)

def log_database_health():
    # Server startup diagnostic: categories only; no secrets, hostnames or private rows.
    state=configuration_status()
    print('STROYKIT DB CONFIG: '+state,flush=True)
    if state!='configuration_looks_valid':return
    try:
        db=Supabase()
        for table in ('studio_projects','studio_problem_bank'):
            try:
                db.request(table, {'select':'id','limit':1})
                print('STROYKIT DB HEALTH '+table+': accessible',flush=True)
            except urllib.error.HTTPError as error:
                print('STROYKIT DB HEALTH '+table+': HTTP '+str(error.code),flush=True)
            except Exception:
                print('STROYKIT DB HEALTH '+table+': connection_error',flush=True)
    except Exception:
        print('STROYKIT DB HEALTH: configuration_error',flush=True)

if __name__=='__main__':
    smoke_test_strategy()
    log_database_health()
    port=int(os.environ.get('PORT','8765'))
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
