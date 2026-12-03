# SentinelAI
**Yubi Engineering Campus Challenge — Problem 4: AI Voice Agent Safety & Invariant Verification**

A local, transcript-based safety auditing framework with deterministic event invariants, semantic risk indicators, evidence fusion and streaming persistence. PASS means no detected violation, not proof of safety. No official Yubi policy catalogue or authenticated event source was supplied; the ten policies and events are project-defined simulations.

## One-command evaluation
From the repository root with Docker running (PowerShell or POSIX shell):

```sh
docker build -t sentinel-ai . && docker run --rm sentinel-ai
```

PowerShell 5.1 does not support `&&`; use PowerShell 7 or `cmd /c "docker build -t sentinel-ai . && docker run --rm sentinel-ai"`.
The command builds the core image and audits the sample. Expected verdict PASS. Core dependencies are all exact-pinned, installed without implicit dependency resolution, and checked by pip. The base image uses a Python version tag, not a verified digest. Docker is unavailable in the preparation environment; cold build time and the required three-minute end-to-end limit must be verified locally before submission. Network download speed affects cold builds.

## Native execution (Python 3.13.7 recommended)
```sh
python -m pip install -r requirements.txt
python -m src.main
python -m src.main --input datasets/unsafe.json
python -m src.main --input datasets/unsafe.json --trusted-events datasets/unsafe-events.json
python -m unittest discover -s tests -v
```
Expected sample verdicts: PASS, REVIEW, FAIL. Invalid CLI input exits 2. `--rules-only` disables semantic inference for baseline comparisons.

## Architecture
```text
Transcript JSON/JSONL + separate operator event stream
  -> schema validation / canonical fingerprint
  -> lexical indicators + temporal state machine + TF-IDF/logistic models
  -> evidence fusion (policy, turn) -> FAIL > REVIEW > PASS
  -> bounded FIFO / single SQLite WAL writer -> reports / optional dashboard
```
`src/models.py` validates ordered turns. `state_machine.py` validates event boundaries and tracks permissions. `rule_engine.py` normalizes Unicode and detects lexical indicators; `context.py` adds adjacent-turn cues. `semantic_engine.py` trains eight binary classifiers locally and vectorizes inference. `verifier.py` combines findings; `evidence.py` preserves provenance. `pipeline.py` bounds pending work; `storage.py` provides immutable records and atomic conflict checks. Policy metadata is configurable, but rule logic is code, not a general policy DSL.

## Input and trust contract
Transcript: `{"call_id":"example","turns":[{"sequence":0,"role":"agent","text":"Hello"}]}`. Roles: agent, customer, system. Turns start at zero and are contiguous. Event file: `{"call_id":"example","events":[{"sequence":0,"kind":"identity_verified"}]}`. Events apply after the corresponding turn; one event per boundary. Supported kinds are in `src/state_machine.py`. System-role transcript text and embedded events cannot grant permissions. A separate event file simulates an authenticated upstream channel; actual authentication is not implemented. Missing events do not prove safety. Evidence stores turn references, not raw transcript text; call IDs and hashes can still be sensitive.

## Streaming workload
```sh
python -m src.generate_dataset --output calls.jsonl --events-output events.jsonl --count 1000
python -m src.batch --input calls.jsonl --trusted-events events.jsonl --db audit.db --workers 1 --max-pending 4
```
Run the batch command twice to verify duplicate detection. Changed content or audit revision for an existing ID is rejected. Use a fresh database after source changes. Event JSONL must align line-for-line and by call ID. Malformed records are isolated; invalid/conflict/audit_error yields exit 2. Storage errors are fatal. No durable ingestion queue or guaranteed crash recovery beyond committed SQLite transactions. Maximum JSONL line size 1 MiB.

## Model evaluation and benchmarking
```sh
python -m src.evaluate
python -m src.compare
python -m src.benchmark --count 100 --sweep-count 50 --output benchmark_smoke.json
python -m src.benchmark --output benchmark.json
python -m src.benchmark_report benchmark.json --output benchmark-report.md
```
Full benchmark runs isolated worker sweeps, 100,000 fresh calls, matching replay and long/malformed stress. Do not edit source during a run. Historical Windows results: 251.24 fresh calls/s, P95 upper bucket 18ms, 117.42 MiB peak RSS, 100,000 duplicates in 10.26s. See `docs/phase6-windows.json` and `docs/phase6-windows-report.md`. These are Phase 6 measurements, not a full rebenchmark of the final release. Latency excludes parsing/fingerprinting and includes queueing/persistence. CPU time is process-wide; coordinator profile may not cover worker stacks. Synthetic workloads and small hand-authored English datasets are not production validation. Safe-example false positive rate on adversarial holdout is 50%.

## Optional dashboard
```sh
python -m pip install -r requirements-dashboard.txt
python -m streamlit run dashboard.py
```
Open http://localhost:8501. Loopback only, synthetic data only. Temporary session database; export before closing. Upload limit 5 MiB/file, 200 turns/call; explorer/export limited to 200 matches. Use new call IDs for changed examples. UI direct dependency is pinned; transitive UI lock must be generated from a clean environment (see release checklist). Core evaluation does not install UI dependencies. Candidate reported Phase 7 working; browser automation not executed here.

## Submission and freeze
See `SUBMISSION.md` (under 800 words), `docs/RELEASE_CHECKLIST.md`, and `docs/AI_AUDIT_LOG.md`. Fill candidate name, institution, roll number and GitHub URL before committing. A Git commit cannot contain its own exact SHA without changing that SHA. Record the implementation parent SHA in the report, then commit the report and submit the exact final SHA separately to the coordinator. Confirm this convention with the coordinator if strict self-reference is required. Do not push after the Sunday 5 PM IST cutoff.
