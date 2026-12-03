# SentinelAI benchmark report

Environment: `{'python': '3.13.5 (main, Jul 15 2026, 20:25:40) [GCC 14.2.0]', 'platform': 'Linux-6.18.64-x86_64-with-glibc2.41', 'logical_cpus': 5}`

| Run | Workers | Counts | Seconds | Stored/s | P95 ms | CPU s | Peak RSS MiB | Integrity |
|---|---:|---|---:|---:|---:|---:|---:|---|
| sweep-1 | 1 | {'stored': 1000} | 1.369 | 730.38 | 7 | 1.845 | 162.65625 | ok |
| sweep-2 | 2 | {'stored': 1000} | 1.852 | 539.85 | 20 | 2.092 | 164.00390625 | ok |
| sweep-4 | 4 | {'stored': 1000} | 2.050 | 487.75 | 52 | 2.170 | 164.6796875 | ok |
| sweep-8 | 8 | {'stored': 1000} | 1.609 | 621.66 | 63 | 2.046 | 164.78125 | ok |
| full | 1 | {'stored': 100000} | 146.651 | 681.89 | 8 | 122.232 | 166.8984375 | ok |
| replay | 1 | {'conflict': 100000} | 2.300 | 0.00 | 1 | 3.116 | 164.78125 | ok |
| long-mixed | 1 | {'stored': 90, 'invalid': 10} | 1.754 | 51.31 | 132 | 2.432 | 163.53515625 | ok |
| stable-fresh-10k | 1 | {'stored': 10000} | 14.347 | 696.99 | 8 | 12.841 | 163.8359375 | ok |
| stable-replay-10k | 1 | {'duplicate': 10000} | 0.264 | 0.00 | 1 | 0.923 | 164.4609375 | ok |

Fresh insertion throughput excludes model initialization. Latency begins after parsing and fingerprinting; includes queue and persistence. Replay skips inference for committed matching inputs. Peak RSS includes initialization; CPU time includes all threads. Coordinator profile does not profile worker stacks. Synthetic workload is not a production capacity guarantee.

## Experimental caveats
The reporting module was added during the full run, changing the source fingerprint. The 100,000 replay therefore correctly rejected all records as revision conflicts; it was not a successful duplicate replay. A separate stable 10,000 fresh/replay experiment verified 10,000 duplicates. The worker sweep overlapped regression testing; repeat under controlled conditions. CPU host AMD EPYC 9V74, cgroup quota 4 CPUs. The profile output includes worker entries in this environment; thread coverage is not guaranteed across Python versions. The long workload was profiled, so its throughput includes profiling overhead.
