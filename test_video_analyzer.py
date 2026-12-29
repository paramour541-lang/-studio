"""Offline regression checks for the sampled-frame video analyzer.

No API calls, no Supabase, no user media and no paid requests.
"""
import base64
import os
import unittest
from unittest.mock import patch

import video_analyzer as va


class VideoAnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.jpeg=base64.b64encode(b"\xff\xd8"+b"x"*300).decode("ascii")
        self.mp4=base64.b64encode(b"\x00\x00\x00\x18ftypisom"+b"x"*1000).decode("ascii")

    def test_requires_paid_consent(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY":"test"}, clear=False):
            with self.assertRaisesRegex(ValueError, "подтверждение"):
                va.analyze({"frames":[{"time":0.5,"jpeg":self.jpeg}]})

    def test_valid_sample(self):
        frames=va._frames([{"time":0.4,"jpeg":self.jpeg},{"time":1.1,"jpeg":self.jpeg}])
        self.assertEqual(len(frames),2)

    def test_out_of_order_timestamps(self):
        with self.assertRaises(ValueError):
            va._frames([{"time":4,"jpeg":self.jpeg},{"time":3,"jpeg":self.jpeg}])

    def test_blocks_oversized_or_incorrect_upload(self):
        with self.assertRaises(ValueError):
            va._frames([{"time":0,"jpeg":base64.b64encode(b"plain file"*40).decode("ascii")}])
        with self.assertRaises(ValueError):
            va._mp4({"include_audio":True,"video_base64":base64.b64encode(b"bad video"*80).decode("ascii")})

    def test_qa_never_certifies_full_video_from_samples(self):
        payload={"approved_paid_analysis":True,"frames":[{"time":1.0,"jpeg":self.jpeg}]}
        ai={"criteria":[
            {"id":"K05","status":"pass","evidence":"1.0 сек: виден конфликт в первом плане"},
            {"id":"K14","status":"pass","evidence":"1.0 сек: вся геометрия идеальна"},
            {"id":"K15","status":"pass","evidence":"1.0 сек: изделие безопасно и правильно"},
            {"id":"K17","status":"pass","evidence":"1.0 сек: вся музыка и речь идеальны"},
        ],"summary":"Заметен сюжетный конфликт","limitations":"Доступен только один кадр"}
        with patch.dict(os.environ, {"OPENAI_API_KEY":"test"}, clear=False), patch.object(va,"_vision",return_value=ai):
            result=va.analyze(payload)
        statuses={x["id"]:x["status"] for x in result["qa"]["criteria"]}
        self.assertEqual(statuses["K05"],"pass")
        self.assertEqual(statuses["K14"],"not_checked")
        self.assertEqual(statuses["K15"],"not_checked")
        self.assertEqual(statuses["K17"],"not_checked")
        self.assertFalse(result["release_ready"])
        self.assertIsNone(result["transcript"])

    def test_qa_reports_visible_errors(self):
        payload={"approved_paid_analysis":True,"frames":[{"time":1.0,"jpeg":self.jpeg}]}
        ai={"criteria":[{"id":"K14","status":"fail",
                         "evidence":"1.0 сек: забор сменил форму между планами"}],
            "summary":"Обнаружена ошибка","limitations":"Неполная выборка"}
        with patch.dict(os.environ, {"OPENAI_API_KEY":"test"}, clear=False), patch.object(va,"_vision",return_value=ai):
            result=va.analyze(payload)
        self.assertIn("K14",[x["id"] for x in result["next_fixes"]])
        self.assertFalse(result["release_ready"])


if __name__=="__main__":
    unittest.main()
