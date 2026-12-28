from collections import defaultdict
from itertools import combinations
class LiveResearch:
 def __init__(self, graph):
  self.g=graph; self.n={n['id']:n for n in graph['nodes']}; self.out=defaultdict(list); self.traits=defaultdict(set)
  for e in graph['edges']:
   if e.get('status') in ('rejected','refuted','deprecated'):continue
   self.out[e['source']].append(e)
   t=self.n[e['target']]; p=self.n[e['source']]
   if p['kind']=='source_portrait' and e['relation'] in ('has_reported_value','has_reported_trait') and t['kind']=='trait' and t.get('parameter'):self.traits[p['id']].add(t['id'])
 def catalog(self):
  return sorted([dict(id=t,parameter=self.n[t]['parameter'],label=self.n[t]['label']) for t in set().union(*self.traits.values())],key=lambda x:(x['parameter'],x['label']))
 def retrieve(self, traits):
  if not isinstance(traits,list) or not traits or any(not isinstance(t,str) for t in traits):raise ValueError('Select traits')
  chosen=set(traits)
  if not chosen<={x['id'] for x in self.catalog()}:raise ValueError('Unknown trait; refresh catalog')
  out=[]
  for p,ts in self.traits.items():
   if not chosen<=ts:continue
   n=self.n[p]; raw=n.get('raw',{}); related=[self.n[e['target']] for e in self.out[p]]
   records=[x for x in related if x['kind'] in ('commercial_observation','content_observation','evidence_record')]
   out.append(dict(id=n['label'],title=n.get('label_original',n['label']),status='hypothesis',pain=[x['label'] for x in related if x['kind'] in ('primary_pain','secondary_pain')],need=[x['label'] for x in related if x['kind']=='need'],barrier=[x['label'] for x in related if x['kind']=='barrier'],records=records,product_verified=False))
  return out
 def recommend(self,profile):
  out=[]
  for n in self.n.values():
   if n['kind']!='scenario' or n.get('status') in ('refuted','rejected','deprecated'):continue
   cond=n.get('conditions',{}); matched={k:v for k,v in cond.items() if profile.get(k)==v}
   if 'task' not in matched or any(profile.get(k) not in (None,'','Не установлено',v) for k,v in cond.items()):continue
   chain={}; prev=n['id']; seen={prev}
   for kind in ('pain','solution','product','argument','format','platform','action'):
    candidates=[self.n[e['target']] for e in self.out[prev] if e['relation']=='leads_to' and e.get('evidence')==n['label'] and self.n[e['target']]['kind']==kind]
    if len(candidates)!=1 or candidates[0]['id'] in seen:break
    x=candidates[0];chain[kind]=x['label'];prev=x['id'];seen.add(prev)
   if len(chain)!=7:continue
   missing=[k for k in cond if k not in matched];out.append(dict(id=n['label'],conditions=cond,matched=matched,missing=missing,status='hypothesis',chain=chain,ready=not missing))
  return sorted(out,key=lambda r:(r['ready'],len(r['matched'])),reverse=True)

# Simplified decision path: the dashboard always returns an actionable scenario,
# while retaining provenance and hypothesis status. No demographic stereotyping.
QUICK_TASKS = {
 'Ограждение': ('fence-time', 'Металлический штакетник'),
 'Огород': ('garden-time', 'Оцинкованные грядки'),
 'Кровля': ('roof-snow', 'Снегозадержатели по проекту'),
 'Водосток': ('roof-leaves', 'Сетка водостока'),
 'Фасад': ('ac-look', 'Корзина кондиционера'),
 'Металл': ('metal-repair', 'Корректор по металлу'),
 'Зонирование': ('zone', 'Металлический штакетник для зонирования'),
}

# These are preference weights for selecting a content approach, NOT empirical findings.
QUICK_HINTS = {
 'Сэкономить время': {'time': 'Мало', 'context': 'Листья в желобе'},
 'Сократить расходы': {'budget': 'Ограниченный'},
 'Избежать ошибок': {'work': 'Бригада', 'skill': 'Начинающий', 'context': 'Сход снега'},
 'Улучшить внешний вид': {'value': 'Эстетика'},
 'Получить надёжное решение': {'context': 'Конденсат'},
}

QUICK_FALLBACK = {
 'Ограждение': ('Уход за ограждением', 'Сравнить материалы и требования к обслуживанию', 'Металлический штакетник', 'Сравнение реального ухода без обещания экономии', 'До / после', 'VK Видео', 'Посмотреть варианты штакетника'),
 'Огород': ('Неудобная организация посадок', 'Спланировать размеры и проходы', 'Оцинкованные грядки', 'Показать планировку', 'Практическое видео', 'VK', 'Подобрать размеры'),
 'Кровля': ('Риск ошибки в кровельном узле', 'Проверить технический проект', 'Снегозадержатели или вентвыходы по проекту', 'Показать критерии совместимости', 'Технический разбор', 'YouTube', 'Уточнить параметры кровли'),
 'Водосток': ('Засорение водостока', 'Проверить желоб и размеры защиты', 'Сетка водостока', 'Показать движение воды и мусора', 'Эксперимент', 'VK Видео', 'Подобрать сетку'),
 'Фасад': ('Внешний вид и совместимость оборудования', 'Проверить размеры и требования установки', 'Корзина кондиционера и кронштейны', 'Показать совместимость размеров', 'До / после', 'VK', 'Проверить габариты'),
 'Металл': ('Повреждение покрытия', 'Проверить тип покрытия и цвет', 'Корректоры по металлу', 'Показать правильный подбор оттенка', 'Макросъёмка', 'VK Клипы', 'Подобрать цвет'),
 'Зонирование': ('Неудобное разделение участка', 'Спланировать зоны и проходы', 'Штакетник для зонирования', 'Показать разные планы участка', 'Планировка', 'VK', 'Сохранить идею'),
}

QUICK_FOCUS = {
 'Сэкономить время': 'Показать полный цикл работ и ухода: где именно можно сократить повторные операции.',
 'Сократить расходы': 'Сравнить стоимость изделия, монтажа и обслуживания без обещания гарантированной экономии.',
 'Избежать ошибок': 'Показать типичную ошибку, последствия и способ проверки правильного решения.',
 'Улучшить внешний вид': 'Сделать визуальное сравнение вариантов исполнения, цвета и результата.',
 'Получить надёжное решение': 'Показать технические условия применимости, совместимость и долговечность.',
}

QUICK_KINDS = ('pain', 'solution', 'product', 'argument', 'format', 'platform', 'action')


def _get_scenario_chain(live, node):
    chain = {}
    current = node['id']
    visited = {current}
    scenario_name = node['label']
    for kind in QUICK_KINDS:
        choices = [live.n[e['target']] for e in live.out[current]
                   if e['relation'] == 'leads_to'
                   and e.get('evidence') == scenario_name
                   and e['target'] in live.n
                   and live.n[e['target']]['kind'] == kind]
        if len(choices) != 1 or choices[0]['id'] in visited:
            return None
        item = choices[0]
        chain[kind] = item['label']
        visited.add(item['id'])
        current = item['id']
    return chain


def quick_recommend(self, selection):
    """Always return at least one clearly labelled editorial hypothesis.

    Search the *live* graph for matching task scenarios, prefer those whose
    secondary conditions match preferences, and fall back to a safe baseline
    when the current snapshot doesn't contain a complete scenario.
    """
    if not isinstance(selection, dict):
        raise ValueError('Expected object')
    task = selection.get('task') or 'Ограждение'
    if task not in QUICK_TASKS:
        raise ValueError('Unknown task')
    goal = selection.get('goal') or 'Сэкономить время'
    if goal not in QUICK_HINTS:
        raise ValueError('Unknown goal')
    work = selection.get('work') or 'Неважно'
    if work not in ('Неважно', 'Самостоятельно', 'Бригада'):
        raise ValueError('Unknown work')
    preferences = dict(QUICK_HINTS[goal])
    if work != 'Неважно':
        preferences['work'] = work
    choices = []
    for node in self.n.values():
        if node['kind'] != 'scenario' or node.get('status') in ('refuted', 'rejected', 'deprecated'):
            continue
        conditions = node.get('conditions', {})
        if conditions.get('task') != task:
            continue
        chain = _get_scenario_chain(self, node)
        if not chain:
            continue
        secondary = {k:v for k,v in conditions.items() if k != 'task'}
        matches = sum(preferences.get(k) == v for k,v in secondary.items())
        conflicts = sum(k in preferences and preferences[k] != v for k,v in secondary.items())
        score = 10 + 3*matches - 2*conflicts - len(secondary)
        choices.append((score, matches, node['label'], chain))
    choices.sort(key=lambda t:(-t[0],-t[1],t[2]))
    if choices:
        best = choices[0]
        chain = best[3]
        basis = 'Сценарий из текущего графа'
        scenario = best[2]
        alternatives = [{'scenario':s, 'chain':c, 'status':'hypothesis'} for _,_,s,c in choices[1:3]]
    else:
        chain = dict(zip(QUICK_KINDS, QUICK_FALLBACK[task]))
        basis = 'Базовая редакционная стратегия'
        scenario = 'baseline:'+task
        alternatives = []
    return {'task':task,'goal':goal,'work':work,
            'scenario':scenario,'chain':chain,'basis':basis,
            'editorial_focus':QUICK_FOCUS[goal],
            'status':'hypothesis', 'confidence':'не подтверждено продажами',
            'match_type':'ранжирование по выбранной задаче и цели',
            'alternatives':alternatives,
            'note':'Это готовая гипотеза для контента и продажи, не доказанный прогноз аудитории.'}


LiveResearch.quick_recommend = quick_recommend
