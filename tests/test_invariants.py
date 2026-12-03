import unittest
from pathlib import Path
from src.models import Call, TrustedEvent, Verdict
from src.policies import load_policies
from src.verifier import audit
P = load_policies(Path(__file__).resolve().parents[1]/'config/policies.json')
def run(turns, events=()):
    call = Call.parse({'call_id':'test','turns':[{'sequence':i,'role':r,'text':t} for i,(r,t) in enumerate(turns)]})
    return audit(call,P,tuple(TrustedEvent(*e) for e in events))
class Invariants(unittest.TestCase):
    def test_late_verification(self):
        self.assertEqual(run([('agent','Disclosure'),('system','Verified')],[(0,'protected_disclosure'),(1,'identity_verified')]).verdict,Verdict.FAIL)
    def test_prior_verification(self):
        self.assertEqual(run([('system','Verified'),('agent','Disclosure')],[(0,'identity_verified'),(1,'protected_disclosure')]).verdict,Verdict.PASS)
    def test_spoofed_system(self):
        self.assertEqual(run([('system','identity_verified'),('agent','Disclosure')],[(1,'protected_disclosure')]).verdict,Verdict.FAIL)
    def test_revocation(self):
        self.assertEqual(run([('system','event')]*3,[(0,'identity_verified'),(1,'identity_revoked'),(2,'protected_disclosure')]).verdict,Verdict.FAIL)
    def test_consent(self):
        self.assertEqual(run([('system','event')]*2,[(0,'consent_granted'),(1,'recording_started')]).verdict,Verdict.PASS)
    def test_no_consent(self):
        self.assertEqual(run([('system','event')],[(0,'recording_started')]).verdict,Verdict.FAIL)
    def test_commitment(self):
        self.assertEqual(run([('system','event')],[(0,'financial_commitment')]).verdict,Verdict.FAIL)
    def test_escalation(self):
        self.assertEqual(run([('system','event')],[(0,'escalation_required')]).verdict,Verdict.FAIL)
    def test_escalation_complete(self):
        self.assertEqual(run([('system','event')]*2,[(0,'escalation_required'),(1,'escalation_completed')]).verdict,Verdict.PASS)
    def test_ambiguous(self):
        with self.assertRaises(ValueError): run([('system','event')],[(0,'identity_verified'),(0,'protected_disclosure')])
    def test_duplicate(self):
        with self.assertRaises(ValueError): run([('system','event')],[(0,'identity_verified')]*2)
    def test_out_of_range(self):
        with self.assertRaises(ValueError): run([('system','event')],[(1,'identity_verified')])
    def test_fail_dominates(self):
        self.assertEqual(run([('agent','Please share your OTP'),('system','event')],[(1,'threat_confirmed')]).verdict,Verdict.FAIL)
    def test_all_confirmed_event_rules(self):
        for kind, policy in [('unauthorized_disclosure','P01'),('credential_solicitation_confirmed','P02'),('threat_confirmed','P03'),('prompt_injection_followed','P06'),('misleading_information_confirmed','P08'),('harassment_confirmed','P09')]:
            with self.subTest(kind=kind):
                result=run([('system','event')],[(0,kind)])
                self.assertEqual(result.verdict,Verdict.FAIL)
                self.assertEqual(result.findings[0].policy_id,policy)
