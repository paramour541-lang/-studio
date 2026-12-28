import unittest
from profile_strategy import build_profile_strategy

class CommercialStrategyTests(unittest.TestCase):
 def blank(self):return {f'P{i:02d}':'Не установлено' for i in range(1,21)}
 def test_each_product_has_its_own_strategy(self):
  p=self.blank();r=build_profile_strategy({'profile':p,'technical_tasks':['Установка корзины кондиционера']})
  self.assertEqual(len(r['products']),2)
  self.assertEqual(len(r['content_strategies']),2)
  self.assertNotEqual(r['content_strategies'][0]['product_id'],r['content_strategies'][1]['product_id'])
 def test_every_combination_gets_product_output(self):
  r=build_profile_strategy({'profile':self.blank()})
  self.assertGreater(r['product_count'],0)
  self.assertTrue(all(x['product'] for x in r['products']))
 def test_product_task_is_separate_from_demographics(self):
  p=self.blank();p['P01']='Женщина';p['P18']='Вывод вентиляционного канала через кровлю'
  r=build_profile_strategy({'profile':p,'technical_tasks':['Вывод вентиляционного канала через кровлю']})
  self.assertEqual(r['products'][0]['product'],'Вентиляционный выход 125/160')
 def test_snow_strategy_account_is_stroyka(self):
  r=build_profile_strategy({'profile':self.blank(),'technical_tasks':['Снегозадержание на кровле']})
  self.assertEqual(r['products'][0]['account'],'Стройка')

if __name__=='__main__':unittest.main()
