"""Bounded thread pool; only the coordinator touches SQLite."""
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from dataclasses import asdict
from hashlib import sha256
import json
from time import perf_counter
from src.models import Call, TrustedEvent
from src.state_machine import index_events
from src.verifier import audit
from src.metrics import Metrics


def fingerprint(call, events):
    data = [asdict(call), [asdict(e) for e in sorted(events,key=lambda e:e.sequence)]]
    return sha256(json.dumps(data,sort_keys=True,ensure_ascii=True).encode()).hexdigest()


def process(records, storage, policies, semantic, revision, workers=4, max_pending=16, on_error=lambda line,status: None):
    if not 1 <= workers <= 64 or not workers <= max_pending <= 1024: raise ValueError('Invalid worker or queue bounds')
    metrics = Metrics(); pending = deque()
    def work(call, events):
        return audit(call, policies, events, semantic)
    def drain():
        line, fp, started, future = pending.popleft()
        try: result = future.result()
        except Exception:
            metrics.record('audit_error',perf_counter()-started); on_error(line,'audit_error'); return
        # Storage errors are fatal: never report persistence success on failed writes.
        status = storage.save(result,fp,revision)
        metrics.record(status,perf_counter()-started)
        if status == 'conflict': on_error(line,status)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        try:
            for line, raw, event_data in records:
                try:
                    call = Call.parse(raw)
                    events = tuple(TrustedEvent(**e) for e in event_data)
                    index_events(events,len(call.turns))
                    fp = fingerprint(call,events)
                except (ValueError,TypeError,KeyError,AttributeError):
                    metrics.record('invalid'); on_error(line,'invalid'); continue
                started = perf_counter()
                status = storage.lookup(call.call_id, fp, revision)
                if status is not None:
                    metrics.record(status, perf_counter()-started)
                    if status == "conflict": on_error(line,status)
                    continue
                pending.append((line,fp,started,pool.submit(work,call,events)))
                if len(pending) >= max_pending: drain()
        except KeyboardInterrupt:
            # Finish already accepted records; a second interrupt may abort.
            while pending: drain()
            raise
        while pending: drain()
    return metrics.report()
