import unittest
from content_studio import catalog, clean_idea, scenario_drafts, validate_stage, factual_analysis, PRODUCTS, PAIN_CATEGORIES, next_stage

IDEA={'title':'Ошибка монтажа снегозадержателей','product_id':'snow','pain_code':PAIN_CATEGORIES[5],
      'problem':'Снег сходит на парковку','universal_interest':'Непредсказуемое событие, цена небольшой ошибки'}

class StudioTests(unittest.TestCase):
 def test_catalog_includes_all_assortment(self):
  self.assertEqual(len(catalog()['products']),len(PRODUCTS))
  self.assertEqual(len(catalog()['pains']),14)
 def test_idea_validation(self):
  self.assertEqual(clean_idea(IDEA)['product_id'],'snow')
  with self.assertRaises(ValueError):clean_idea(dict(IDEA,product_id='nonexistent'))
  with self.assertRaises(ValueError):clean_idea(dict(IDEA,pain_code='some made-up pain'))
 def test_three_distinct_drafts_for_every_product(self):
  for product in PRODUCTS:
   data=scenario_drafts(dict(IDEA,product_id=product))
   self.assertEqual([x['id'] for x in data['drafts']],['mass','bridge','utility'])
   self.assertEqual(len({x['hook'] for x in data['drafts']}),3,product)
   self.assertTrue(all(x['beats'] and x['technical_checks'] for x in data['drafts']))
 def test_selected_concepts_not_all_six(self):
  drafts=scenario_drafts(IDEA)['drafts']
  self.assertTrue(all(2<=len(d['concepts'])<6 for d in drafts))
 def test_validate_stages(self):
  self.assertTrue(validate_stage('preproduction',{'direction':'bridge','approved':True})['approved'])
  with self.assertRaises(ValueError):validate_stage('preproduction',{'technical_qa':True})
  with self.assertRaises(ValueError):validate_stage('production',{'approved':'true'})
  with self.assertRaises(ValueError):validate_stage('analysis',{'decision':'random'})
 def test_cycle(self):
  self.assertEqual(next_stage('idea'),'preproduction')
  self.assertEqual(next_stage('publication'),'analysis')
  self.assertEqual(next_stage('analysis'),'analysis')
 def test_no_fake_metrics(self):
  result=factual_analysis([], 'my-project')
  self.assertEqual(result['records'],0)
  self.assertFalse(result['proposed_tests'])
 def test_deduplicate_snapshots(self):
  rows=[{'id':'one','strategy_id':'proj','platform':'VK','post_id':'a','measured_at':'2026-01-02T00:00:00Z','views':100,'shares':1},
        {'id':'two','strategy_id':'proj','platform':'VK','post_id':'a','measured_at':'2026-01-03T00:00:00Z','views':140,'shares':2},
        {'id':'other','strategy_id':'unrelated','platform':'VK','post_id':'b','measured_at':'2026-01-04T00:00:00Z','views':300}]
  result=factual_analysis(rows,'proj')
  self.assertEqual(result['records'],1)
  self.assertEqual(result['items'][0]['views'],140)

if __name__=='__main__':unittest.main()
