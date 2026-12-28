"""STROYKIT Content Studio: editorial drafts and factual analysis, isolated from the portrait matrix.

No audience-performance hypotheses are represented as facts. All rule changes require approval.
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from profile_strategy import PAIN_CATEGORIES, PRODUCTS

STAGES = ('idea','preproduction','production','publication','analysis')
CONCEPTS = {
    'anderson':'Андерсон — идея, познавательный разрыв, изменение понимания',
    'scqa':'SCQA — ситуация, осложнение, вопрос, ответ',
    'reynolds':'Рейнольдс — визуальная ясность, один смысл на кадр',
    'heath':'Хизы — простота, неожиданность, конкретность, достоверность, эмоция, история',
    'berger':'Бергер — причины распространения STEPPS',
    'fitzpatrick':'Фитцпатрик — проверка реальных ситуаций и действий, без выдуманной потребности',
}

# Three distinct creative directions per product. These are scenario *drafts*,
# never predictions of future reach, saves, orders or verified buyer preferences.
PRODUCT_EDITORIAL = {
 'snow':{
    'human':'кто-то почти завершил работу, но одно событие всё перечеркнуло',
    'mass':'Человек только расчистил дорожку — и сверху снова сходит снег.',
    'bridge':'Машина стоит под скатом. Снег уже начал двигаться.',
    'utility':'Где снегозадержатель должен находиться относительно свеса и опор?',
    'proof':'Непрерывная геометрия ската, реальный сход снега, трубчатая система с кронштейнами вдоль свеса; монтаж по инструкции.',
    'people':'Владелец дома; при необходимости монтажник.',
    'place':'Двор и крыша одного и того же дома; одинаковые размеры и покрытие во всех сценах.',
    'sound':'Сначала естественная тишина, затем звук движущегося снега; точная пауза перед объяснением.'},
 'fence':{
    'human':'ожидание отдыха сталкивается с неожиданной обязанностью',
    'mass':'Приехал на дачу отдохнуть. У старого забора на этот вечер другие планы.',
    'bridge':'Забор выглядит одинаково, пока не изменить угол обзора.',
    'utility':'Почему шаг между планками меняет видимость двора?',
    'proof':'Один и тот же металлический штакетник в сопоставимых ракурсах, стабильная геометрия планок и крепежа.',
    'people':'Владелец участка; сосед допустим только при необходимости сюжета.',
    'place':'Один двор, один забор и одна планировка на всех планах.',
    'sound':'Бытовые шумы и короткие комедийные акценты; минимум дикторского текста.'},
 'vent':{
    'human':'вещь кажется исправной, но внутри скрыта ошибка',
    'mass':'Снаружи крыша выглядит отлично. Почему в доме всё равно проблемы с вентиляцией?',
    'bridge':'Одна ошибка в проходе вентиляции через кровлю меняет всю картину.',
    'utility':'Как сверить 125 или 160 мм с назначением канала и проходным элементом?',
    'proof':'Непрерывный 3D-разрез вентиляционного канала и прохода через то же покрытие; без выдуманных потоков.',
    'people':'Владелец дома; технический специалист в пояснении.',
    'place':'Один дом с одним согласованным кровельным пирогом.',
    'sound':'Спокойная техническая озвучка, короткий звук выделения ошибки.'},
 'ridge':{
    'human':'маленькая невидимая деталь влияет на большую систему',
    'mass':'На первый взгляд конёк просто закрывает стык. Но что происходит под ним?',
    'bridge':'Конёк закрыли красиво. А как теперь выходит воздух?',
    'utility':'Как работает вентиляционный зазор конькового узла?',
    'proof':'Объёмный разрез одного конька, одинаковые слои, прослеживаемый путь воздуха и совместимость ленты.',
    'people':'Хозяин дома; кровельщик.',
    'place':'Кровля одного дома; стабильный коньковый узел.',
    'sound':'Тихий шум ветра и спокойное пояснение причинно-следственной связи.'},
 'mesh':{
    'human':'мелкая повседневная мелочь приводит к неприятному сюрпризу',
    'mass':'Первый осенний дождь показывает, кто поселился в желобе.',
    'bridge':'Листьев немного. Почему вода переливается через край?',
    'utility':'Что происходит с водой и крупным мусором в желобе с защитной сеткой?',
    'proof':'Честное сравнение идентичных желобов и условий потока, без искусственной струйки.',
    'people':'Хозяин дома.',
    'place':'Один фасад и водосток стабильного масштаба.',
    'sound':'Звуки дождя и падающих листьев; без громкого саундтрека.'},
 'basket':{
    'human':'визуальный порядок нарушает одна громоздкая деталь',
    'mass':'Идеальный фасад. И одна деталь, которая перетягивает всё внимание.',
    'bridge':'Как вписать наружный блок кондиционера в фасад и сохранить доступ к нему?',
    'utility':'Какие размеры и сервисные зазоры нужно проверить до выбора корзины?',
    'proof':'Один фасад, один наружный блок, корзина реальных размеров, открытый воздухообмен и обслуживание.',
    'people':'Владелец квартиры или здания; специалист по фасадам.',
    'place':'Один жилой фасад без изменения окон и масштаба.',
    'sound':'Лёгкий контраст «до/после»; пауза для визуального открытия.'},
 'brackets':{
    'human':'крошечная несовместимость останавливает почти завершённую работу',
    'mass':'Всё для монтажа уже на месте. Кроме одной подходящей детали.',
    'bridge':'Корзина подходит по виду, но подойдут ли её кронштейны?',
    'utility':'Как сверить тип корзины и исполнения кронштейнов?',
    'proof':'Реалистичный узел крепления, один фасад, подтверждённые совместимые размеры и нагрузка.',
    'people':'Монтажник и заказчик.',
    'place':'Стена и корзина одного выбранного исполнения.',
    'sound':'Щелчок ошибки в комплектовании, затем объяснение на спокойном фоне.'},
 'beds':{
    'human':'простая перестановка меняет удобство повседневной жизни',
    'mass':'Грядок столько же, а ходить между ними стало заметно неудобнее. Почему?',
    'bridge':'Планировка грядок может облегчить уход — если сначала продумать проходы.',
    'utility':'Как сопоставить высоту грядок, проходы и посадочные зоны?',
    'proof':'Одна схема участка, размеры и проходы постоянны; реальная сборка оцинкованных грядок.',
    'people':'Дачник или садовод.',
    'place':'Один участок с фиксированными границами и проходами.',
    'sound':'Натуральные звуки участка; лёгкий ритм для трансформации.'},
 'corrector':{
    'human':'мелкая царапина неожиданно портит вид большой поверхности',
    'mass':'Одна царапина — и глаз замечает только её.',
    'bridge':'Повреждено только покрытие. Всегда ли нужна замена детали?',
    'utility':'Как проверить тип покрытия и совпадение оттенка перед локальной подкраской?',
    'proof':'Тот же ракурс и освещение до/после; наконечник касается покрытия, без мгновенного магического исчезновения дефекта.',
    'people':'Владелец участка или монтажник.',
    'place':'Одна и та же металлическая поверхность.',
    'sound':'Короткий акцент на царапине, аккуратный диктор, звук движения наконечника.'},
 'screws':{
    'human':'одна маленькая ошибка разрушает впечатление от большой работы',
    'mass':'Работу почти закончили. И тут обнаружился один неверный саморез.',
    'bridge':'Два почти одинаковых самореза. Почему для этого узла подходит только один?',
    'utility':'Что проверить: основание, длину, профиль, шайбу и инструкцию производителя?',
    'proof':'Крупный непрерывный монтажный узел, корректная геометрия шайбы и профиля; физически достоверное течение воды при необходимости.',
    'people':'Монтажник или владелец, выполняющий работы сам.',
    'place':'Один узел одной кровли или ограждения.',
    'sound':'Звук шуруповёрта и фиксации, без лишних шумов.'},
}

DIRECTIONS = (
 {'id':'mass','label':'Массовый вход','goal':'Вызвать любопытство, досмотр и распространение за пределы покупателей.','concepts':['berger','heath','reynolds']},
 {'id':'bridge','label':'Мост к покупке','goal':'Сохранить интерес холодной аудитории и показать товар как решение внутри истории.','concepts':['scqa','heath','anderson','reynolds']},
 {'id':'utility','label':'Глубокая польза','goal':'Помочь разобраться в техническом выборе и дать повод сохранить материал.','concepts':['fitzpatrick','scqa','reynolds']},
)

def catalog() -> dict:
    return {'products':[{'id':k,'name':v['name'],'account':v.get('account','Стройка'),'checks':v.get('checks',[])} for k,v in PRODUCTS.items()],
            'pains':list(PAIN_CATEGORIES),'concepts':[{'id':k,'label':v} for k,v in CONCEPTS.items()],
            'stages':list(STAGES),'directions':list(DIRECTIONS),
            'note':'Аудитория и матрица остаются в Audience Graph. Здесь создаются независимые проекты на той же Supabase.'}

def text(value: Any, label: str, max_len=2000, required=False) -> str:
    if value is None: value=''
    if not isinstance(value,str): raise ValueError(f'{label}: ожидается текст')
    value=value.strip()
    if required and not value: raise ValueError(f'{label}: обязательное поле')
    if len(value)>max_len: raise ValueError(f'{label}: слишком длинное значение')
    return value

def clean_idea(src: Any) -> dict:
    if not isinstance(src,dict): raise ValueError('Некорректная идея')
    product=src.get('product_id')
    if product not in PRODUCTS: raise ValueError('Выберите товар из ассортимента СТРОЙКИТ')
    pain=src.get('pain_code')
    if pain not in PAIN_CATEGORIES: raise ValueError('Выберите одну из 14 утверждённых болей')
    refs=src.get('portrait_refs') or []
    if not isinstance(refs,list) or len(refs)>30: raise ValueError('portrait_refs: список до 30 ссылок')
    refs=[text(ref,'ID портрета',40) for ref in refs if str(ref).strip()]
    return {'title':text(src.get('title'),'Название',160,True),
            'problem':text(src.get('problem'),'Конкретная проблема',1800,True),
            'product_id':product,'pain_code':pain,'portrait_refs':refs,
            'universal_interest':text(src.get('universal_interest'),'Массовый интерес',1800),
            'view_action':text(src.get('view_action'),'Желаемая реакция зрителя',150),
            'commercial_action':text(src.get('commercial_action'),'Коммерческая цель',150),
            'source_note':text(src.get('source_note'),'Источник проблемы',800)}

def scenario_drafts(idea: Any) -> dict:
    i=clean_idea(idea)
    editor=PRODUCT_EDITORIAL[i['product_id']]
    prod=PRODUCTS[i['product_id']]
    problem=i['problem']
    interest=i['universal_interest'] or editor['human']
    hooks={'mass':editor['mass'],'bridge':editor['bridge'],'utility':editor['utility']}
    result=[]
    for direction in DIRECTIONS:
        k=direction['id']
        if k=='mass':
            beats=[f'Показать узнаваемую ситуацию: {editor["mass"]}',
                   'Развить противоречие без названия товара и технического жаргона.',
                   'Показать неожиданный поворот или результат.',
                   'Объяснить, в чём причина, не подменяя её чудесным эффектом.',
                   f'Органично связать проблему с решением: {prod["name"]}.']
        elif k=='bridge':
            beats=[f'Сразу показать осложнение: {editor["bridge"]}',
                   f'Сформулировать естественный зрительский вопрос о проблеме: {problem}.',
                   'Крупно и технически достоверно показать причину.',
                   f'Продемонстрировать применение подходящего решения: {prod["name"]}.',
                   'Завершить проверяемым критерием выбора и органичным товарным переходом.']
        else:
            beats=[f'Показать практический вопрос: {editor["utility"]}',
                   'Сравнить корректные и некорректные варианты при сопоставимых условиях.',
                   f'Продемонстрировать принцип или монтажный узел: {editor["proof"]}',
                   'Объяснить границы применимости, размеры и необходимые проверки.',
                   'Дать короткий вывод, который полезно сохранить.']
        result.append({'id':k,'title':direction['label'],'goal':direction['goal'],
                       'hook':hooks[k],'beats':beats,
                       'concepts':[{'id':c,'label':CONCEPTS[c]} for c in direction['concepts']],
                       'character':editor['people'],'location':editor['place'],
                       'visual':editor['proof'],'audio':editor['sound'],
                       'product_role':'Товар как элемент причинно-следственного решения, не случайная реклама.',
                       'mass_interest':interest,'technical_checks':prod.get('checks',[]),
                       'measurement':{'mass':'Охват, удержание начала, досмотры, пересылки',
                                      'bridge':'Удержание, досмотры, сохранения, переходы к товару при наличии данных',
                                      'utility':'Сохранения, удержание, переходы, обращения по техническим вопросам'}[k],
                       'evidence_status':'Редакционный вариант для проверки, не прогноз результатов'})
    return {'idea':i,'drafts':result}

def validate_stage(stage: str, value: Any) -> dict:
    if stage not in STAGES or stage=='idea': raise ValueError('Некорректный этап')
    if not isinstance(value,dict): raise ValueError('Этап должен быть объектом')
    allowed={
      'preproduction':{'direction','hook','scenario','characters','locations','visual_plan','audio_plan','technical_proof','product_integration','timing','budget','qa_notes','approved'},
      'production':{'version','keyframes_url','silent_video_url','final_video_url','visual_qa','technical_qa','brand_qa','audio_qa','notes','approved'},
      'publication':{'platform','account','post_url','published_at','mode','caption','creative_version','approved'},
      'analysis':{'observation','proposed_change','decision','evidence_note','approved'}
    }[stage]
    invalid=set(value)-allowed
    if invalid: raise ValueError('Недопустимые поля: '+', '.join(sorted(invalid)))
    out={}
    for k,v in value.items():
        if k.endswith('_qa') or k=='approved':
            if not isinstance(v,bool): raise ValueError(k+': ожидается булево значение')
            out[k]=v
        else: out[k]=text(v,k,12000)
    if stage=='preproduction' and 'direction' in out and out['direction'] not in {d['id'] for d in DIRECTIONS}:
        raise ValueError('Неизвестная сценарная механика')
    if stage=='analysis' and 'decision' in out and out['decision'] not in {'','retain','revise','test','stop'}:
        raise ValueError('Неизвестное решение')
    return out

def next_stage(stage: str) -> str:
    if stage not in STAGES: raise ValueError('Неизвестный этап')
    idx=STAGES.index(stage)
    return STAGES[min(idx+1,len(STAGES)-1)]

def factual_analysis(metrics: list[dict], project_id: str) -> dict:
    """Use latest fact snapshot per (platform, post_id), never sum historical snapshots."""
    matched=[r for r in metrics if r.get('strategy_id')==project_id]
    latest={}
    for row in matched:
        k=(row.get('platform'),row.get('post_id'))
        if k not in latest or str(row.get('measured_at',''))>str(latest[k].get('measured_at','')):
            latest[k]=row
    items=sorted(latest.values(),key=lambda x:str(x.get('measured_at','')),reverse=True)
    if not items: return {'records':0,'items':[],'observations':['Нет загруженных фактических метрик, связанных с проектом. Причины эффективности оценивать нельзя.'], 'proposed_tests':[],'note':'Статистика не заменяется экспертными оценками.'}
    notes=[]
    for r in items:
        v=r.get('views'); share=r.get('shares'); saves=r.get('saves')
        phrases=[str(r.get('platform') or 'Площадка'),str(r.get('post_id') or 'Публикация')]
        if v is not None: phrases.append(f'просмотров: {v}')
        if share is not None: phrases.append(f'пересылок: {share}')
        if saves is not None: phrases.append(f'сохранений: {saves}')
        if r.get('completion_rate_pct') is not None: phrases.append(f'досмотр: {r["completion_rate_pct"]}%')
        notes.append(' · '.join(phrases))
    return {'records':len(items),'items':items,'observations':notes,
            'proposed_tests':['Для проверки хука сравнить версии одного ролика на сопоставимой аудитории и площадке.',
                              'Для проверки товарного перехода сопоставлять реальные переходы по ссылке или статистику карточки, если доступны.'],
            'note':'Показаны только последние фактические снимки на публикацию; сравнения разных площадок и окон наблюдения не считаются доказательством причин.'}
