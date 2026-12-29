"""Non-destructive editorial revisions of existing STROYKIT Studio projects.

Works on stored scripts, production notes and optionally factual metrics.
Does NOT inspect video frames or audio; no video analysis is claimed.
"""
from __future__ import annotations
from content_studio import scenario_drafts, clean_idea, factual_analysis
from profile_strategy import PRODUCTS

MODES = {
 'light': 'Точечная переработка',
 'story': 'Сценарная переработка',
 'rethink': 'Новая концепция той же проблемы',
}

def available_projects(projects):
    return [
        {'id':p['id'],'title':p.get('title',''), 'product_id':p.get('product_id',''),
         'stage':p.get('stage','idea'), 'has_video':bool((p.get('production') or {}).get('final_video_url')
                                              or (p.get('production') or {}).get('silent_video_url')
                                              or (p.get('publication') or {}).get('post_url')),
         'has_preproduction':bool((p.get('preproduction') or {}).get('scenario'))}
        for p in projects if p.get('id') and p.get('idea')
    ]

def plan_revision(source, metrics=None, latest_qa=None):
    idea=clean_idea(source.get('idea'))
    drafts=scenario_drafts(idea)['drafts']
    pre=source.get('preproduction') or {}
    production=source.get('production') or {}
    pub=source.get('publication') or {}
    previous_hook=pre.get('hook') or '(нет сохранённого хука)'
    previous_scenario=pre.get('scenario') or '(сценарий не сохранён)'
    statistics=factual_analysis(metrics or [],source['id'])
    has_stats=bool(statistics.get('records'))
    latest_qa=latest_qa if isinstance(latest_qa,dict) else {}
    fixes=latest_qa.get('next_fixes') or []
    if not isinstance(fixes,list):fixes=[]
    qa_fixes=[('K'+str(item.get('id','')) if not str(item.get('id','')).startswith('K') else str(item.get('id'))) +
              ': ' + str(item.get('fix',''))[:300] for item in fixes[:20] if isinstance(item,dict) and item.get('fix')]
    plans=[]
    for mode,direction in (('light','bridge'),('story','bridge'),('rethink','mass')):
        draft=next(d for d in drafts if d['id']==direction)
        if mode=='light':
            changes=[
                'Оставить исходные технически корректные сцены, если они подтверждены просмотром видео.',
                'Проверить и при необходимости усилить первые секунды, сохранив основной смысл.',
                'Убрать лишние паузы и повторяющиеся фрагменты.',
                'Не менять товар и технические конструкции без проверки совместимости.'
            ]
            hook=previous_hook if pre.get('hook') else draft['hook']
        elif mode=='story':
            changes=[
                'Перестроить драматургию через узнаваемый конфликт и естественный вопрос.',
                'Выстроить последовательность причина → визуальное доказательство → решение.',
                'Сохранить прежние персонажи и локации, если они не мешают смыслу и их исходники доступны.',
                'Показывать товар как необходимую часть решения, а не случайный рекламный кадр.'
            ]
            hook=draft['hook']
        else:
            changes=[
                'Сохранить подтверждённую проблему и товар, но изменить точку входа для холодного зрителя.',
                'Построить самостоятельную историю с новым конфликтом или неожиданным наблюдением.',
                'Создать новую раскадровку, не копируя сцены исходного ролика.',
                'Технический механизм проверить отдельно до создания визуала.'
            ]
            hook=next(d for d in drafts if d['id']=='mass')['hook']
        if qa_fixes:
            changes=changes+['Учесть выявленные ошибки последнего QA: '+'; '.join(qa_fixes)]
        plans.append({
            'id':mode,'name':MODES[mode], 'direction':direction,
            'hook':hook,'changes':changes,'new_beats':draft['beats'],
            'characters':pre.get('characters') or draft['character'],
            'locations':pre.get('locations') or draft['location'],
            'audio':pre.get('audio_plan') or draft['audio'],
            'technical_checks':PRODUCTS[idea['product_id']].get('checks',[]),
            'concepts':[x['id'] for x in draft['concepts']],
            'estimate':'Стоимость определяется после проверки доступных исходников и текущих тарифов.',
        })
    return {
        'source_id':source['id'],'original_title':source.get('title',''),
        'source_video_url':production.get('final_video_url') or production.get('silent_video_url') or pub.get('post_url') or '',
        'source_video_available':bool(production.get('final_video_url') or production.get('silent_video_url') or pub.get('post_url')),
        'original_hook':previous_hook,'original_scenario':previous_scenario,
        'factual_metrics':statistics.get('observations',[]),
        'metrics_available':has_stats,
        'last_video_qa_available':bool(latest_qa),
        'last_video_qa_fixes':qa_fixes,
        'evidence_note':('Доступна фактическая статистика публикации. Она не устанавливает причину результата без сравнения версий.'
                         if has_stats else 'Фактические метрики этой версии отсутствуют; нельзя заявлять, что изменение повысит просмотры.'),
        'scope_note':('Аудит основан на сохранённом сценарии и последнем отчёте по выборочным кадрам MP4. Это НЕ полный покадровый просмотр и НЕ оценка саундтрека.' if latest_qa else 'Аудит основан на сохранённых данных проекта, НЕ на просмотре MP4. Кадры и звук требуют отдельной видеоэкспертизы.'),
        'plans':plans,
    }

def build_revision(source, mode):
    if mode not in MODES: raise ValueError('Неизвестный режим переработки')
    idea=clean_idea(source.get('idea'))
    report=plan_revision(source)
    chosen=next(x for x in report['plans'] if x['id']==mode)
    original_pre=source.get('preproduction') or {}
    original_production=source.get('production') or {}
    new_title=(MODES[mode]+': '+str(source.get('title') or idea['title']))[:160]
    revised={**idea, 'title':new_title,
             'source_note':('Переработка '+str(source['id'])+'; '+str(idea.get('source_note') or ''))[:800]}
    new_pre={
        'direction':chosen['direction'],'hook':chosen['hook'],
        'scenario':'\n'.join(f'{i+1}. {v}' for i,v in enumerate(chosen['new_beats'])),
        'characters':chosen['characters'],'locations':chosen['locations'],
        'visual_plan':('\n'.join(chosen['changes'])+
                       '\nПокадровую сверку исходного MP4 выполнить до анимации. '+str(original_pre.get('visual_plan') or '')),
        'technical_proof':('Обязательные проверки: '+'; '.join(chosen['technical_checks'])+
                           '\nРеалистичность и применимость товара проверить по инструкции; не выдавать вымышленные испытания за факты.'),
        'audio_plan':chosen['audio']+'\nОзвучку синхронизировать с новыми сценами после просмотра оригинала.',
        'product_integration':str(original_pre.get('product_integration') or ('Товар СТРОЙКИТ: '+PRODUCTS[idea['product_id']]['name'])),
        'timing':str(original_pre.get('timing') or 'Вертикаль 9:16; тайминг согласовать по исходным кадрам.'),
        'budget':'Платные генерации — только после утверждения лимита и раскадровки.',
        'qa_notes':('Режим: '+MODES[mode]+'. Оригинал: '+str(source['id'])+
                    '. Техпроверка исходных кадров не проведена; правки пока являются редакционным планом. '+
                    'Исходный MP4: '+str(original_production.get('final_video_url') or original_production.get('silent_video_url') or '')+
                    '\nСохранить исходник неизменным. Требуется отдельное утверждение.'),
        'approved':False
    }
    return revised,new_pre
