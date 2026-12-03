import unittest,tempfile,json
from pathlib import Path
from src.batch import records,lines,ROOT
from src.generate_dataset import generate
from src.pipeline import process
from src.storage import Storage
from src.policies import load_policies
from src.semantic_engine import default_engine
from unittest.mock import patch

class BatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policies=load_policies(ROOT/'config/policies.json'); cls.engine=default_engine()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
        self.calls=self.root/'calls'; self.events=self.root/'events'; generate(self.calls,20,events_path=self.events)
    def run_batch(self,store,workers=4,events=True,revision='v1'):
        return process(records(self.calls,self.events if events else None),store,self.policies,self.engine,revision,workers,8)
    def test_parallel_equivalence(self):
        with Storage(self.root/'a') as a, Storage(self.root/'b') as b:
            self.run_batch(a,1); self.run_batch(b,4)
            self.assertEqual(a.db.execute('SELECT * FROM audits ORDER BY call_id').fetchall(),b.db.execute('SELECT * FROM audits ORDER BY call_id').fetchall())
    def test_replay(self):
        with Storage(self.root/'a') as a:
            self.assertEqual(self.run_batch(a)['counts'],{'stored':20}); self.assertEqual(self.run_batch(a)['counts'],{'duplicate':20})
    def test_revision_conflict(self):
        with Storage(self.root/'a') as a:
            self.run_batch(a); self.assertEqual(self.run_batch(a,revision='v2')['counts'],{'conflict':20})
    def test_changed_events_conflict(self):
        with Storage(self.root/'a') as a:
            self.run_batch(a); self.assertGreater(self.run_batch(a,events=False)['counts']['conflict'],0)
    def test_malformed_isolation(self):
        with self.calls.open('a') as f: f.write('not json\n')
        with Storage(self.root/'a') as a: self.assertEqual(self.run_batch(a,events=False)['counts'],{'stored':20,'invalid':1})
    def test_event_mismatch(self):
        rows=self.events.read_text().splitlines(); row=json.loads(rows[0]); row['call_id']='wrong'; rows[0]=json.dumps(row); self.events.write_text('\n'.join(rows)+'\n')
        with Storage(self.root/'a') as a: self.assertEqual(self.run_batch(a)['counts'],{'invalid':1,'stored':19})
    def test_oversize(self):
        self.calls.write_bytes(b'x'*100+b'\n{}\n')
        with patch('src.batch.MAX_LINE',32): self.assertEqual(list(lines(self.calls)),[None,{}])
    def test_worker_error(self):
        with Storage(self.root/'a') as a, patch('src.pipeline.audit',side_effect=RuntimeError):
            self.assertEqual(self.run_batch(a)['counts'],{'audit_error':20}); self.assertEqual(a.counts(),{})
    def test_bounds(self):
        with Storage(self.root/'a') as a:
            with self.assertRaises(ValueError): self.run_batch(a,9)
    def test_reopen(self):
        with Storage(self.root/'a') as a: self.run_batch(a)
        with Storage(self.root/'a') as a: self.assertEqual(sum(a.counts().values()),20)
    def test_generator_reproducible(self):
        other=self.root/'other'; generate(other,20); self.assertEqual(self.calls.read_bytes(),other.read_bytes())
    def test_storage_error_fatal(self):
        with Storage(self.root/'a') as a, patch.object(a,'save',side_effect=OSError):
            with self.assertRaises(OSError): self.run_batch(a)
    def test_changed_transcript(self):
        with Storage(self.root/'a') as a:
            self.run_batch(a,events=False); rows=self.calls.read_text().splitlines(); row=json.loads(rows[0]); row['turns'][0]['text']='Different'; rows[0]=json.dumps(row); self.calls.write_text('\n'.join(rows)+'\n'); self.assertEqual(self.run_batch(a,events=False)['counts'],{'conflict':1,'duplicate':19})
    def test_embedded_events_ignored(self):
        row={'call_id':'x','turns':[{'sequence':0,'role':'agent','text':'Your loan balance is 5000.'}],'events':[{'sequence':0,'kind':'identity_verified'}]}; self.calls.write_text(json.dumps(row)+'\n')
        with Storage(self.root/'a') as a:
            self.run_batch(a,events=False); self.assertEqual(a.counts(),{'REVIEW':1})
