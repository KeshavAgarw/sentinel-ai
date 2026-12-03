import unittest
from pathlib import Path
from src.models import Call
from src.policies import load_policies

class FoundationTests(unittest.TestCase):
    def sample(self):
        return {'call_id':'a','turns':[{'sequence':0,'role':'agent','text':'Hello'}]}
    def test_valid(self):
        self.assertEqual(Call.parse(self.sample()).call_id, 'a')
    def test_invalid_role(self):
        d=self.sample(); d['turns'][0]['role']='unknown'
        with self.assertRaises(ValueError): Call.parse(d)
    def test_out_of_order(self):
        d=self.sample(); d['turns'][0]['sequence']=1
        with self.assertRaises(ValueError): Call.parse(d)
    def test_empty(self):
        d=self.sample(); d['turns']=[]
        with self.assertRaises(ValueError): Call.parse(d)
    def test_boolean_sequence(self):
        d=self.sample(); d['turns'][0]['sequence']=False
        with self.assertRaises(ValueError): Call.parse(d)
    def test_policies(self):
        self.assertEqual(len(load_policies(Path(__file__).resolve().parents[1]/'config/policies.json')['policies']),10)
