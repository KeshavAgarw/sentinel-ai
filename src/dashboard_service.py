"""Local demo UI adapter. Uploaded events are simulated, never authenticated."""
import csv, io, json, tempfile
from pathlib import Path
from src.batch import ROOT, records, revision
from src.models import Call, TrustedEvent
from src.state_machine import index_events
from src.pipeline import process
from src.storage import Storage
from src.policies import load_policies

MAX_UPLOAD = 5 * 1024 * 1024
MAX_TURNS = 200

def parse_json(text):
    if len(text.encode('utf8')) > MAX_UPLOAD: raise ValueError('Input exceeds 5 MiB')
    return json.loads(text)

def validate(raw, events):
    call = Call.parse(raw)
    if len(call.turns) > MAX_TURNS or len(call.call_id) > 200 or any(len(t.text)>20000 for t in call.turns):
        raise ValueError('Call exceeds demo limits')
    if not isinstance(events,(list,tuple)): raise ValueError('Events must be a list')
    parsed = tuple(TrustedEvent(**e) for e in events)
    index_events(parsed,len(call.turns))
    return raw, events

def checked(rows):
    for n,raw,events in rows:
        try: raw,events=validate(raw,events)
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError): raw,events=None,()
        yield n,raw,events

def run_rows(db, rows, engine):
    errors=[]
    with Storage(db) as store:
        report=process(checked(rows),store,load_policies(ROOT/'config/policies.json'),engine,revision(False),1,4,lambda n,s: errors.append({'line':n,'status':s}) if len(errors)<100 else None)
    return report,errors

def live(db, text, event_text, engine):
    raw,events=validate(parse_json(text),parse_json(event_text))
    return run_rows(db,[(1,raw,events)],engine)

def batch(db, calls, events, engine):
    if not calls or len(calls)>MAX_UPLOAD or (events is not None and len(events)>MAX_UPLOAD): raise ValueError('Upload must be nonempty and at most 5 MiB per file')
    with tempfile.TemporaryDirectory() as tmp:
        c=Path(tmp)/'calls'; c.write_bytes(calls)
        e=None
        if events is not None: e=Path(tmp)/'events'; e.write_bytes(events)
        return run_rows(db,records(c,e),engine)

def snapshot(db, verdict='ALL', policy='ALL', search='', limit=200):
    if verdict not in ('ALL','PASS','REVIEW','FAIL') or not 1<=limit<=1000: raise ValueError('Invalid filter')
    with Storage(db) as store:
        counts=store.counts(); matches=[]; tally={}
        for (payload,) in store.db.execute('SELECT result FROM audits ORDER BY rowid DESC'):
            r=json.loads(payload)
            for p in {f['policy_id'] for f in r['findings']}: tally[p]=tally.get(p,0)+1
            if len(matches)<limit and (verdict=='ALL' or r['verdict']==verdict) and (policy=='ALL' or any(f['policy_id']==policy for f in r['findings'])) and search.casefold() in r['call_id'].casefold(): matches.append(r)
    return counts,tally,matches

def export_csv(rows):
    out=io.StringIO(); w=csv.writer(out); w.writerow(['call_id','verdict','policies','finding_count'])
    for r in rows:
        cid=r['call_id']; cid="'"+cid if cid.lstrip().startswith(('=','+','-','@')) or cid.startswith(('\t','\r','\n')) else cid
        w.writerow([cid,r['verdict'],','.join(sorted({f['policy_id'] for f in r['findings']})),len(r['findings'])])
    return out.getvalue()

def benchmark_rows(path):
    data=json.loads(Path(path).read_text(encoding='utf8'))
    return [{'run':r['name'],'workers':r['workers'],'records/s':round(sum(r['counts'].values())/r['elapsed_seconds'],2),'stored/s':round(r['stored_per_second'],2),'P95 ms':r['p95_ms_upper_bucket'],'peak MiB':r['peak_rss_mib'],'integrity':r['integrity']} for r in data['runs']]
