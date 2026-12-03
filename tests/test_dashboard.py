import json,tempfile,unittest
from pathlib import Path
from src.dashboard_service import live,batch,snapshot,export_csv,benchmark_rows,validate
from src.batch import ROOT
from src.semantic_engine import default_engine

class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.engine=default_engine()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.db=Path(self.tmp.name)/'audit.db'
    def test_live_replay(self):
        text=(ROOT/'datasets/sample.json').read_text(); self.assertEqual(live(self.db,text,'[]',self.engine)[0]['counts'],{'stored':1}); self.assertEqual(live(self.db,text,'[]',self.engine)[0]['counts'],{'duplicate':1})
    def test_invalid(self):
        with self.assertRaises(ValueError): live(self.db,'{}','[]',self.engine)
    def test_batch_isolation(self):
        raw=json.loads((ROOT/'datasets/sample.json').read_text()); data=(json.dumps(raw)+'\nnot json\n').encode(); self.assertEqual(batch(self.db,data,None,self.engine)[0]['counts'],{'stored':1,'invalid':1})
    def test_filter_evidence(self):
        text=(ROOT/'datasets/unsafe.json').read_text(); events=json.loads((ROOT/'datasets/unsafe-events.json').read_text())['events']; live(self.db,text,json.dumps(events),self.engine); counts,tally,rows=snapshot(self.db,'FAIL','P04','demo'); self.assertEqual(counts,{'FAIL':1}); self.assertEqual(len(rows),1); self.assertIn('P04',tally); self.assertEqual(snapshot(self.db,'PASS')[2],[])
    def test_csv_formula(self): self.assertIn("'=1+1",export_csv([{'call_id':'=1+1','verdict':'PASS','findings':[]}]))
    def test_benchmark(self): self.assertEqual(len(benchmark_rows(ROOT/'docs/phase6-windows.json')),7)
    def test_upload_limit(self):
        with self.assertRaises(ValueError): batch(self.db,b'x'*(5*1024*1024+1),None,self.engine)
    def test_event_type(self):
        with self.assertRaises(ValueError): validate(json.loads((ROOT/'datasets/sample.json').read_text()),{})
