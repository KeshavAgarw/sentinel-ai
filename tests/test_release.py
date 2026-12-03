import json, tempfile, unittest
from pathlib import Path
from src.models import Call, TrustedEvent
from src.state_machine import index_events
from src.pipeline import process
from src.storage import Storage
from src.policies import load_policies
from src.batch import ROOT

class ReleaseTests(unittest.TestCase):
    def test_surrogate_id_rejected(self):
        with self.assertRaises(ValueError): Call.parse({'call_id':'\ud800','turns':[{'sequence':0,'role':'agent','text':'hello'}]})
    def test_surrogate_text_rejected(self):
        with self.assertRaises(ValueError): Call.parse({'call_id':'x','turns':[{'sequence':0,'role':'agent','text':'\ud800'}]})
    def test_unhashable_event_kind(self):
        with self.assertRaises(ValueError): index_events([TrustedEvent(0,[])],1)
    def test_invalid_id_does_not_abort_batch(self):
        good={'call_id':'good','turns':[{'sequence':0,'role':'agent','text':'hello'}]}
        with tempfile.TemporaryDirectory() as tmp:
            with Storage(Path(tmp)/'a.db') as store:
                report=process([(1,dict(good,call_id='\ud800'),()),(2,good,())],store,load_policies(ROOT/'config/policies.json'),None,'release',1,1)
                self.assertEqual(report['counts'],{'invalid':1,'stored':1})
