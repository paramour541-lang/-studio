import unittest
from profile_strategy import build_profile_strategy, PROFILE_FIELDS, PAIN_CATEGORIES, PRODUCTS

class ProfileStrategyTests(unittest.TestCase):
    def blank(self):
        return {f'P{i:02d}':'Не установлено' for i in range(1,21)}

    def test_exactly_twenty_fields_are_returned(self):
        result=build_profile_strategy({'profile':self.blank()})
        self.assertEqual(len(result['profile']),20)
        self.assertEqual(set(result['profile']),set(PROFILE_FIELDS))

    def test_blank_profile_still_returns_full_assortment_and_strategies(self):
        result=build_profile_strategy({'profile':self.blank()})
        self.assertGreaterEqual(result['product_count'],10)
        self.assertEqual(result['product_count'],len(result['content_strategies']))
        self.assertTrue(all(x['product'] for x in result['products']))
        self.assertTrue(all(x['storyboard'] and x['hook'] and x['cta'] for x in result['content_strategies']))

    def test_air_conditioner_basket_returns_basket_and_brackets_separately(self):
        p=self.blank(); p['P18']='Установка корзины кондиционера'
        result=build_profile_strategy({'profile':p,'technical_tasks':['Установка корзины кондиционера']})
        names=[x['product'] for x in result['products']]
        self.assertIn('Корзина кондиционера',names)
        self.assertIn('Кронштейны для корзины кондиционера',names)
        self.assertEqual(len(names),2)

    def test_broad_roof_task_returns_all_roof_product_strategies(self):
        p=self.blank()
        result=build_profile_strategy({'profile':p,'technical_tasks':['Кровельные работы — подобрать решения']})
        names={x['product'] for x in result['products']}
        self.assertTrue({'Трубчатые снегозадержатели','Вентиляционный выход 125/160','Коньковая вентиляционная лента','Сетка на водосток','Саморезы по металлу'}.issubset(names))

    def test_selected_multiple_tasks_deduplicate_same_product(self):
        p=self.blank()
        result=build_profile_strategy({'profile':p,'technical_tasks':['Замена старого ограждения','Устройство нового ограждения участка']})
        self.assertEqual([x['product'] for x in result['products']],['Металлический штакетник'])

    def test_snow_guards_are_stroyka_only(self):
        p=self.blank()
        result=build_profile_strategy({'profile':p,'technical_tasks':['Снегозадержание на кровле']})
        snow=next(x for x in result['products'] if x['product']=='Трубчатые снегозадержатели')
        self.assertEqual(snow['account'],'Стройка')

    def test_missing_technical_details_do_not_block_product_strategy(self):
        p=self.blank()
        result=build_profile_strategy({'profile':p,'technical_tasks':['Снегозадержание на кровле']})
        snow=next(x for x in result['products'] if x['product']=='Трубчатые снегозадержатели')
        self.assertTrue(snow['missing_technical_details'])
        self.assertTrue(snow['storyboard'])

    def test_demographics_do_not_change_task_product(self):
        p1=self.blank();p2=self.blank();p1['P01']='Мужчина';p2['P01']='Женщина';p1['P18']='Снегозадержание на кровле';p2['P18']='Снегозадержание на кровле'
        a=build_profile_strategy({'profile':p1,'technical_tasks':['Снегозадержание на кровле']})
        b=build_profile_strategy({'profile':p2,'technical_tasks':['Снегозадержание на кровле']})
        self.assertEqual([x['product'] for x in a['products']],[x['product'] for x in b['products']])

    def test_primary_pain_only_approved_fourteen(self):
        p=self.blank();p['P12']='Протечки и сырость'
        with self.assertRaises(ValueError):build_profile_strategy({'profile':p})

    def test_secondary_pains_only_approved_fourteen(self):
        p=self.blank();p['P12']=PAIN_CATEGORIES[2]
        with self.assertRaises(ValueError):build_profile_strategy({'profile':p,'secondary_pains':['Протечки и сырость']})

    def test_primary_cannot_repeat_as_secondary(self):
        p=self.blank();p['P12']=PAIN_CATEGORIES[2]
        with self.assertRaises(ValueError):build_profile_strategy({'profile':p,'secondary_pains':[PAIN_CATEGORIES[2]]})

    def test_unknown_task_is_rejected(self):
        with self.assertRaises(ValueError):build_profile_strategy({'profile':self.blank(),'technical_tasks':['Ремонт крыши вообще']})

if __name__=='__main__':unittest.main()
