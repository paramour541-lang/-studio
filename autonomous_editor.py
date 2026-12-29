"""STROYKIT Content Studio: automatic editorial selection and complete preproduction drafts.

Deterministic and source-traceable first-stage planner. It does NOT run image/video
models, spend credits, authorize publication, or turn hypotheses into facts.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from content_studio import scenario_drafts
from profile_strategy import PRODUCTS, PAIN_CATEGORIES

VALID_CODES={x[:3] for x in PAIN_CATEGORIES}
DIRECTION_LABELS={'mass':'Массовый вход','bridge':'Мост к покупке','utility':'Глубокая польза'}

def eligible(rows: list[dict], existing: list[dict] | None = None, limit: int = 20) -> list[dict]:
    """Rank existing source-linked problem records and avoid prior production of identical ideas."""
    used={(str(x.get('product_id')),str(x.get('problem','')).casefold().strip()) for x in (existing or [])}
    acceptable=[]
    for p in rows:
        product=p.get('product_id')
        pain=p.get('pain_code')
        situation=str(p.get('situation') or '').strip()
        if product not in PRODUCTS or pain not in VALID_CODES or len(situation)<20:
            continue
        if p.get('state')=='archived' or p.get('cause_status') not in ('not_verified','documented','technically_verified'):
            continue
        if (str(product),situation.casefold()) in used:
            continue
        # Ordered review states first, but source-traceability and diversity matter more.
        quality=4 if p.get('evidence_status')=='verified' else 2 if p.get('evidence_status')=='observed' else 0
        readiness=2 if p.get('state')=='approved' else 1 if p.get('state')=='reviewed' else 0
        interest=1 if p.get('human_interest') else 0
        acceptable.append((quality+readiness+interest,p))
    acceptable.sort(key=lambda t:(-t[0],str(t[1].get('id',''))))
    out=[]; seen_products=set()
    # One storyline per product in each automatic batch, for editorial diversity.
    for _,p in acceptable:
        if p['product_id'] not in seen_products:
            out.append(p);seen_products.add(p['product_id'])
        if len(out)>=limit:break
    for _,p in acceptable:
        if len(out)>=limit:break
        if p['id'] not in {q['id'] for q in out}:out.append(p)
    return out

def idea_from_problem(p: dict) -> dict:
    if p.get('product_id') not in PRODUCTS or p.get('pain_code') not in VALID_CODES:
        raise ValueError('Недопустимый товар или код боли')
    situation=str(p.get('situation') or '').strip()
    if not situation:raise ValueError('Пустая проблемная ситуация')
    name=PRODUCTS[p['product_id']]['name']
    return {
        'title':f'{name}: {situation[:105]}',
        'problem':situation,
        'product_id':p['product_id'],
        'pain_code':p['pain_code']+' · '+next(x.split(' · ',1)[1] for x in PAIN_CATEGORIES if x.startswith(p['pain_code'])),
        'portrait_refs':list(p.get('portrait_refs') or [])[:30],
        'universal_interest':str(p.get('human_interest') or ''),
        'view_action':'Досмотр, сохранение, пересылка',
        'commercial_action':'Понимание товарного решения без прямого рекламного давления',
        'source_note':('Банк проблем '+str(p.get('id'))+'; '+str(p.get('source_url') or '')+'; доказательность: '+str(p.get('evidence_status') or 'hypothesis'))[:800]
    }

def full_preproduction(p: dict, direction: str = 'bridge') -> dict:
    """Create all 12 approved preproduction fields without paid generation."""
    if direction not in DIRECTION_LABELS:raise ValueError('Неизвестный сценарный подход')
    idea=idea_from_problem(p)
    drafts=scenario_drafts(idea)['drafts']
    draft=next(d for d in drafts if d['id']==direction)
    prod=PRODUCTS[p['product_id']]
    steps=draft['beats']
    shots=[
        ('0.0–1.5 с','Крупный план конфликта',steps[0]),
        ('1.5–3.5 с','Общий план той же локации',steps[1]),
        ('3.5–6.0 с','Макро / разрез проблемы',steps[2]),
        ('6.0–9.0 с','Технически достоверное действие',steps[3]),
        ('9.0–12.0 с','Результат в том же пространстве',steps[4]),
        ('12.0–14.0 с','Финальная понятная деталь','Показать продукт и проверяемый критерий его выбора; без выдуманных характеристик.')
    ]
    scene='\n'.join(f'{i+1}. {a} — {b}. {desc}' for i,(a,b,desc) in enumerate(shots))
    checks='; '.join(prod.get('checks') or [])
    approaches='; '.join(DIRECTION_LABELS[x['id']]+': '+x['hook'] for x in drafts)
    source=str(p.get('source_url') or 'источник не указан')
    return {
        'direction':direction,
        'hook':draft['hook'],
        'scenario':scene,
        'characters':draft['character']+' Персонажи появляются только если усиливают сюжет. Постоянная внешность, одежда и поведение в каждом плане; рот без озвучки не двигается.',
        'locations':draft['location']+' Пространство, предметы, цвет и геометрия не меняются между кадрами.',
        'visual_plan':'Вертикаль 9:16; реалистичный объёмный визуал, без плоских 2D-схем и встроенных надписей.\n'+scene+'\nВ каждом кадре неизменны конструкция изделия, размеры, освещение и монтажный узел. Все изображения согласовать до анимации.',
        'technical_proof':draft['visual']+'\nОбязательные инженерные проверки: '+checks+'\nНе создавать неподтверждённые тесты, физические эффекты, расчёты и обещания. До съёмки технический смысл проверяется по первоисточникам и инструкциям.',
        'audio_plan':draft['audio']+'\nНабросок озвучки: '+draft['hook']+' Далее по кадрам объяснить проблему и её причину; закончить естественным выводом. Музыка лицензированная или оригинальная; голос по соответствующей ветке Стройка/DIY. Шумы не маскируют речь.',
        'product_integration':'Товар: '+prod['name']+'. Товар демонстрируется как часть решения, а не произвольная рекламная вставка. В финале плашка «СтройКит» в безопасной зоне; CTA и маркировку сверить с площадкой и законодательством. Направление: '+prod.get('account','Стройка')+'.',
        'timing':'9:16; ориентир 14 секунд, 6 планов. Хук в первые 1.5 секунды. Перед анимацией определить покадровый тайминг и озвучку.',
        'budget':'Платные изображения, видео и TTS НЕ запускать до утверждения концепции и лимита. Для сметы запросить текущие тарифы выбранных моделей; не выдавать вымышленную стоимость.',
        'qa_notes':'СТАНДАРТ v0.3: K01–K20 применяются при создании и анализе; обязательные K01 (источник проблемы), K14 (непрерывность), K15 (техническая достоверность), K19 (применимость). Критические ошибки блокируют публикацию. Проверка структуры не доказывает прохождение критериев; результат смотрите в /studio/qa.\nСтатус: редакционная версия, нужна проверка. Исходная проблема: '+str(p.get('id'))+'. Источник: '+source+'. Уровень доказательности: '+str(p.get('evidence_status') or 'hypothesis')+'. Альтернативные подходы (без покупки генераций): '+approaches+'. Контроль: 1) логическая связность SCQA; 2) интерес холодного зрителя; 3) техническая корректность; 4) одинаковые объект/детали; 5) бюджет; 6) место товара; 7) нативность; 8) субтитры в безопасной зоне. Изменение правил — только после утверждения.',
        'approved':False
    }

def preview(rows: list[dict], existing: list[dict], limit: int=3) -> dict:
    chosen=eligible(rows,existing,limit=max(1,min(10,int(limit))))
    return {'candidates':[{'problem_id':p['id'],'product_id':p['product_id'],
      'product_name':PRODUCTS[p['product_id']]['name'],'pain_code':p['pain_code'],
      'situation':p['situation'],'human_interest':p.get('human_interest',''),
      'evidence_status':p.get('evidence_status','hypothesis'),'source_url':p.get('source_url',''),
      'drafts':[{'direction':d['id'],'hook':d['hook'],'concepts':[c['id'] for c in d['concepts']]} for d in scenario_drafts(idea_from_problem(p))['drafts']]}
      for p in chosen],
     'count':len(chosen),
     'note':'Сценарии — редакционные проекты, не подтверждённая статистика и не готовое видео.'}
