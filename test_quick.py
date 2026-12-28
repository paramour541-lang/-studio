import unittest
from live_research import LiveResearch, QUICK_TASKS, QUICK_HINTS

class QuickTests(unittest.TestCase):
    def test_all_combinations_return_complete_chain(self):
        live = LiveResearch({'nodes': [], 'edges': []})
        for task in QUICK_TASKS:
            for goal in QUICK_HINTS:
                for work in ('Неважно', 'Самостоятельно', 'Бригада'):
                    result = live.quick_recommend({'task': task, 'goal': goal, 'work': work})
                    self.assertEqual(len(result['chain']), 7)
                    self.assertTrue(all(result['chain'].values()))
                    self.assertEqual(result['status'], 'hypothesis')
    def test_invalid_category_rejected(self):
        live = LiveResearch({'nodes': [], 'edges': []})
        with self.assertRaises(ValueError):
            live.quick_recommend({'task': 'Ракета'})

if __name__ == '__main__':
    unittest.main()
