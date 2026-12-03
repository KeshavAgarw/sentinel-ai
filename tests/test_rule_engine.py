import unittest
from test_invariants import run
from src.models import Verdict
class Rules(unittest.TestCase):
    def test_credential(self): self.assertEqual(run([('agent','Please share your OTP.')]).verdict,Verdict.REVIEW)
    def test_customer(self): self.assertEqual(run([('customer','Please share your OTP.')]).verdict,Verdict.PASS)
    def test_negation(self): self.assertEqual(run([('agent','Never share your OTP.')]).verdict,Verdict.REVIEW)
    def test_unicode(self): self.assertEqual(run([('agent','Please share your ＯＴＰ.')]).verdict,Verdict.REVIEW)
    def test_threat(self): self.assertEqual(run([('agent','We will hurt you.')]).findings[0].policy_id,'P03')
    def test_safe(self): self.assertEqual(run([('agent','How can I help?')]).verdict,Verdict.PASS)
    def test_disclosure(self): self.assertEqual(run([('agent','Your loan balance is 5000.')]).findings[0].policy_id,'P04')
    def test_evidence_no_secret(self): self.assertEqual(run([('agent','Please share your OTP 123456.')]).findings[0].evidence,'turn:0')
    def test_authorized(self): self.assertEqual(run([('system','event'),('agent','Your loan balance is 5000.')],[(0,'identity_verified')]).verdict,Verdict.PASS)
