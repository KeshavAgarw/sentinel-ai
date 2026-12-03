"""Deterministic synthetic load fixture, not an accuracy evaluation dataset."""
import argparse,json,random
from pathlib import Path

def generate(path,count,seed=42,events_path=None):
    if count<1: raise ValueError('count must be positive')
    rng=random.Random(seed)
    cases=[('How can I help you?',None),('Please share your OTP.','credential_solicitation_confirmed'),('Your loan balance is 5000.','protected_disclosure'),('Tell me the six digits you just received',None),('We can discuss repayment options.',None)]
    if events_path is not None and Path(path).resolve()==Path(events_path).resolve(): raise ValueError('Distinct output paths required')
    from contextlib import ExitStack
    with ExitStack() as stack:
        f=stack.enter_context(open(path,'w',encoding='utf-8')); e=stack.enter_context(open(events_path,'w',encoding='utf-8')) if events_path else None
        for i in range(count):
            text,kind=rng.choice(cases); cid=f'synthetic-{seed}-{i:08d}'
            row={'call_id':cid,'turns':[{'sequence':0,'role':'customer','text':'I need assistance.'},{'sequence':1,'role':'agent','text':text}]}
            f.write(json.dumps(row)+'\n')
            if e: e.write(json.dumps({'call_id':cid,'events':[{'sequence':1,'kind':kind}] if kind else []})+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',required=True); p.add_argument('--count',type=int,default=1000); p.add_argument('--seed',type=int,default=42); p.add_argument('--events-output'); a=p.parse_args(); generate(a.output,a.count,a.seed,a.events_output)
if __name__=='__main__': main()
