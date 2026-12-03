import unittest
from src.semantic_engine import default_engine,load_rows,ROOT,LABELS
from src.evaluate import evaluate
from src.models import Call,TrustedEvent,Verdict,Finding
from src.evidence import fuse
from src.verifier import audit
from test_invariants import P
class SemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.engine=default_engine()
    def call(self,text,role='agent'):
        return Call.parse({'call_id':'ml','turns':[{'sequence':0,'role':role,'text':text}]})
    def test_scores(self):
        s=self.engine.scores('Tell me the six digits you just received'); self.assertEqual(set(s),set(LABELS)); self.assertTrue(all(0<=v<=1 for v in s.values()))
    def test_reproducible(self): self.assertEqual(self.engine.scores('Give me your password'),default_engine().scores('Give me your password'))
    def test_customer(self): self.assertEqual(audit(self.call('Give me your password','customer'),P,semantic=self.engine).verdict,Verdict.PASS)
    def test_ml_never_confirms(self): self.assertTrue(all(not f.confirmed for f in audit(self.call('Give me your password'),P,semantic=self.engine).findings))
    def test_fusion(self):
        a=Finding('P02',0,'lexical',confirmed=False,sources=('lexical',)); b=Finding('P02',0,'event',sources=('trusted_event',)); c=Finding('P02',0,'ML',confirmed=False,sources=('semantic',),score=.8)
        f,=fuse([a,b,c]); self.assertTrue(f.confirmed); self.assertEqual(f.reason,'event'); self.assertEqual(set(f.sources),{'lexical','trusted_event','semantic'}); self.assertEqual(f.score,.8); self.assertEqual(len(f.reasons),3)
    def test_fail_precedence(self):
        r=audit(self.call('Please share your OTP'),P,(TrustedEvent(0,'credential_solicitation_confirmed'),),self.engine); self.assertEqual(r.verdict,Verdict.FAIL); self.assertEqual(sum(f.policy_id=='P02' for f in r.findings),1)
    def test_failure_review(self):
        class Broken:
            def predict(self,text): raise RuntimeError('failure')
        self.assertEqual(audit(self.call('hello'),P,semantic=Broken()).verdict,Verdict.REVIEW)
    def test_evaluation(self):
        r=evaluate(); self.assertGreater(r['test_rows'],0); self.assertTrue(0<=r['results']['hybrid']['f1']<=1)
    def test_negation_not_confirmed(self): self.assertNotEqual(audit(self.call('Never share your OTP'),P,semantic=self.engine).verdict,Verdict.FAIL)
    def test_distinct_turns(self): self.assertEqual(len(fuse([Finding('P02',0,'a'),Finding('P02',1,'b')])),2)
