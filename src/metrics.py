"""Bounded-memory latency histogram; quantiles are upper bucket bounds."""
from collections import Counter
from time import perf_counter
from math import ceil

class Metrics:
    def __init__(self):
        self.start = perf_counter(); self.counts = Counter(); self.hist = Counter()
        self.total_ms = 0.; self.max_ms = 0.; self.n = 0
    def record(self, status, seconds=None):
        self.counts[status] += 1
        if seconds is not None:
            ms = seconds * 1000; self.n += 1; self.total_ms += ms
            self.max_ms = max(self.max_ms, ms)
            self.hist[min(ceil(ms), 60000)] += 1
    def report(self):
        elapsed = perf_counter() - self.start
        def percentile(q):
            if not self.n: return None
            count = 0
            for bucket, n in sorted(self.hist.items()):
                count += n
                if count >= ceil(q*self.n): return bucket if bucket < 60000 else '>=59999'
        return {'counts':dict(self.counts), 'elapsed_seconds':elapsed,
                'stored_per_second':self.counts['stored']/max(elapsed,1e-9),
                'latency_samples':self.n,'mean_ms':self.total_ms/self.n if self.n else None,
                'p50_ms_upper_bucket':percentile(.50),'p99_ms_upper_bucket':percentile(.99),'p95_ms_upper_bucket':percentile(.95),'max_ms':self.max_ms}
