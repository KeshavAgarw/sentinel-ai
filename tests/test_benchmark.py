import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from src.benchmark import run
from src.stress import generate_stress
from src.semantic_engine import default_engine,normalize
from src.generate_dataset import generate
from src.metrics import Metrics

class BenchmarkTests(unittest.TestCase):
    def test_vectorized_scores(self):
        e=default_engine()
        for text in ('Please share your OTP','Never share your password','How can I help?'):
            x=e.features.transform([normalize(text)])
            for k,v in e.scores(text).items(): self.assertAlmostEqual(v,e.models[k].predict_proba(x)[0,1],places=12)
    def test_fresh_replay(self):
        with tempfile.TemporaryDirectory() as t:
            c,e,d=[Path(t)/n for n in ('c','e','d')]; generate(c,12,events_path=e)
            self.assertEqual(run(c,e,d,2)['counts'],{'stored':12})
            with patch('src.pipeline.audit',side_effect=AssertionError):
                r=run(c,e,d,2)
            self.assertEqual(r['counts'],{'duplicate':12}); self.assertEqual(r['integrity'],'ok')
    def test_long_mixed(self):
        with tempfile.TemporaryDirectory() as t:
            c,e,d=[Path(t)/n for n in ('c','e','d')]; generate_stress(c,e,10,5,2)
            r=run(c,e,d,2); self.assertEqual(r['counts'],{'stored':5,'invalid':5}); self.assertEqual(r['integrity'],'ok')
    def test_percentiles(self):
        m=Metrics()
        for i in range(1,101): m.record('stored',i/1000)
        r=m.report(); self.assertEqual(r['p50_ms_upper_bucket'],50); self.assertEqual(r['p99_ms_upper_bucket'],99)
