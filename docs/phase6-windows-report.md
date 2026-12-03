# SentinelAI benchmark report

Environment: `{'python': '3.13.7 (tags/v3.13.7:bcee1c3, Aug 14 2025, 14:15:11) [MSC v.1944 64 bit (AMD64)]', 'platform': 'Windows-11-10.0.26200-SP0', 'logical_cpus': 12}`

| Run | Workers | Counts | Seconds | Stored/s | P95 ms | CPU s | Peak RSS MiB | Integrity |
|---|---:|---|---:|---:|---:|---:|---:|---|
| sweep-1 | 1 | {'stored': 1000} | 3.902 | 256.26 | 17 | 2.891 | 114.33203125 | ok |
| sweep-2 | 2 | {'stored': 1000} | 4.052 | 246.80 | 35 | 2.984 | 115.60546875 | ok |
| sweep-4 | 4 | {'stored': 1000} | 4.060 | 246.33 | 70 | 3.094 | 115.671875 | ok |
| sweep-8 | 8 | {'stored': 1000} | 4.142 | 241.42 | 140 | 3.312 | 115.23828125 | ok |
| full | 1 | {'stored': 100000} | 398.027 | 251.24 | 18 | 280.297 | 117.421875 | ok |
| replay | 1 | {'duplicate': 100000} | 10.264 | 0.00 | 1 | 10.891 | 117.96875 | ok |
| long-mixed | 1 | {'stored': 90, 'invalid': 10} | 3.638 | 24.74 | 169 | 3.984 | 113.79296875 | ok |

Fresh insertion throughput excludes model initialization. Latency begins after parsing and fingerprinting; includes queue and persistence. Replay skips inference for committed matching inputs. Peak RSS includes initialization; CPU time includes all threads. Coordinator profile does not profile worker stacks. Synthetic workload is not a production capacity guarantee.
