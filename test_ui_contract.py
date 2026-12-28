from pathlib import Path
import unittest

class UIContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.html=(Path(__file__).parent/'index.html').read_text(encoding='utf-8')
    def test_twenty_profile_fields(self):
        for i in range(1,21):self.assertIn(f'P{i:02d}',self.html)
    def test_no_free_text_profile_fields(self):
        self.assertNotIn('<textarea',self.html.lower())
    def test_all_fourteen_pain_categories(self):
        for i in range(1,15):self.assertIn(f'Б{i:02d}',self.html)
    def test_multiple_technical_tasks_supported(self):
        self.assertIn('technicalTasks',self.html)
        self.assertIn('renderTasks',self.html)
    def test_separate_strategy_cards_supported(self):
        self.assertIn('d.content_strategies.forEach',self.html)
        self.assertIn('productgrid',self.html)
    def test_actual_csv_metrics_import_supported(self):
        self.assertIn('/video-metrics/import',self.html)
        self.assertIn('importmetrics',self.html.lower())
    def test_user_approval_workflow_supported(self):
        self.assertIn('/change-proposals/',self.html)
        self.assertIn('pending_user_approval',self.html)

if __name__=='__main__':unittest.main()
