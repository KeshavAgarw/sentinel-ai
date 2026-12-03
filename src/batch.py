"""JSONL batch CLI. Trusted events require an explicit separate operator-owned stream."""
import argparse, json, sys, hashlib
from pathlib import Path
from itertools import zip_longest
from src.pipeline import process
from src.storage import Storage
from src.policies import load_policies
from src.semantic_engine import default_engine

ROOT = Path(__file__).resolve().parents[1]
MAX_LINE = 1024*1024

def lines(path):
    with open(path,'rb') as f:
        while chunk := f.readline(MAX_LINE+1):
            if len(chunk)>MAX_LINE:
                while not chunk.endswith(b'\n') and (chunk := f.readline(MAX_LINE+1)): pass
                yield None
            else:
                try: yield json.loads(chunk)
                except (ValueError,UnicodeError,RecursionError): yield None

def records(path, events_path=None):
    if events_path is None:
        for n,raw in enumerate(lines(path),1): yield n,raw,()
    else:
        for n,(raw,event) in enumerate(zip_longest(lines(path),lines(events_path)),1):
            if not isinstance(raw,dict) or not isinstance(event,dict) or event.get('call_id') != raw.get('call_id') or not isinstance(event.get('events'),list):
                yield n,None,()
            else: yield n,raw,event['events']

def revision(rules_only):
    h=hashlib.sha256(b'rules-only' if rules_only else b'hybrid')
    for path in sorted([* (ROOT/'src').glob('*.py'), ROOT/'config/policies.json',* (ROOT/'datasets').glob('semantic_*.json'),ROOT/'requirements.txt']):
        h.update(path.name.encode()); h.update(path.read_bytes())
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path); p.add_argument('--db',required=True,type=Path)
    p.add_argument('--trusted-events',type=Path); p.add_argument('--workers',type=int,default=1); p.add_argument('--max-pending',type=int,default=4)
    p.add_argument('--rules-only',action='store_true'); a=p.parse_args()
    try:
        engine=None if a.rules_only else default_engine()
        with Storage(a.db) as store:
            report=process(records(a.input,a.trusted_events),store,load_policies(ROOT/'config/policies.json'),engine,revision(a.rules_only),a.workers,a.max_pending,lambda line,status: print(json.dumps({'line':line,'status':status}),file=sys.stderr))
            report['database_verdicts']=store.counts()
        print(json.dumps(report,indent=2)); return 2 if any(report['counts'].get(k,0) for k in ('invalid','conflict','audit_error')) else 0
    except KeyboardInterrupt: return 130
if __name__=='__main__': sys.exit(main())
