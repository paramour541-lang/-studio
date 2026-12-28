import unittest
from video_analytics import normalize_rows, summarize, validate_change_proposal

BASE={'platform':'VK','post_id':'p1','post_url':'https://vk.com/clip-1','measured_at':'2026-12-17T10:00:00+03:00','source_type':'platform_export'}

class VideoAnalyticsTests(unittest.TestCase):
    def test_normalizes_factual_export(self):
        rows=normalize_rows([BASE|{'views':'1200','reach':'900','completion_rate_pct':'35.5'}],'vk_export.csv')
        self.assertEqual(rows[0]['views'],1200)
        self.assertEqual(rows[0]['reach'],900)
        self.assertEqual(rows[0]['source_file'],'vk_export.csv')

    def test_missing_metrics_remain_null_not_zero(self):
        rows=normalize_rows([BASE])
        self.assertIsNone(rows[0]['views'])
        self.assertIsNone(rows[0]['orders'])

    def test_rejects_non_platform_source(self):
        with self.assertRaises(ValueError):normalize_rows([BASE|{'source_type':'expert_opinion'}])

    def test_requires_source_post_and_timestamp(self):
        with self.assertRaises(ValueError):normalize_rows([{'platform':'VK'}])

    def test_completion_rate_range(self):
        with self.assertRaises(ValueError):normalize_rows([BASE|{'completion_rate_pct':'120'}])

    def test_summary_is_descriptive_and_keeps_groups(self):
        rows=normalize_rows([BASE|{'views':'100','average_watch_seconds':'4'},BASE|{'post_id':'p2','post_url':'https://vk.com/clip-2','views':'300','average_watch_seconds':'8'}])
        s=summarize(rows)
        self.assertEqual(s['records'],2)
        self.assertIn('correlation is not proof of causation',s['note'])

    def test_proposal_requires_evidence_and_test_plan(self):
        with self.assertRaises(ValueError):validate_change_proposal({'title':'Change'})

    def test_proposal_starts_pending_approval(self):
        p=validate_change_proposal({'title':'Improve hook','evidence_summary':'Observed metrics','proposed_change':'Test a different opening','expected_effect':'Increase hold rate','validation_plan':'A/B test same platform and format','metric_record_ids':['m1']})
        self.assertEqual(p['status'],'pending_user_approval')

if __name__=='__main__':unittest.main()
