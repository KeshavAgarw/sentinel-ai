"""Render a measured benchmark JSON as a Markdown report."""
import argparse,json
from pathlib import Path

def render(data):
    rows=['# SentinelAI benchmark report','',f"Environment: `{data['environment']}`",'', '| Run | Workers | Counts | Seconds | Stored/s | P95 ms | CPU s | Peak RSS MiB | Integrity |','|---|---:|---|---:|---:|---:|---:|---:|---|']
    for r in data['runs']:
        rows.append(f"| {r['name']} | {r['workers']} | {r['counts']} | {r['elapsed_seconds']:.3f} | {r['stored_per_second']:.2f} | {r['p95_ms_upper_bucket']} | {r['cpu_seconds']:.3f} | {r['peak_rss_mib']} | {r['integrity']} |")
    rows.extend(['','Fresh insertion throughput excludes model initialization. Latency begins after parsing and fingerprinting; includes queue and persistence. Replay skips inference for committed matching inputs. Peak RSS includes initialization; CPU time includes all threads. Coordinator profile does not profile worker stacks. Synthetic workload is not a production capacity guarantee.'])
    return '\n'.join(rows)+'\n'

def main():
    p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('--output',default='benchmark-report.md'); a=p.parse_args(); Path(a.output).write_text(render(json.loads(Path(a.input).read_text())),encoding='utf8')
if __name__=='__main__': main()
