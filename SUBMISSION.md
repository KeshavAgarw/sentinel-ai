# Problem 4 — AI Voice Agent Safety & Invariant Verification
Candidate Name: Keshav Agarwal
Institution & Roll Identifier: VIT Vellore | 23BCB0049
GitHub Repository Link: https://github.com/KeshavAgarw/sentinel-ai
Target Commit Hash: eaeb011863a8aa58d0a4ae6b87710278d9e83287 (implementation parent; final frozen SHA supplied separately)

## 1. Problem Definition
Audit completed autonomous voice-agent calls continuously at a target of 100,000 calls/day (1.16/s average). Detect policy violations, distinguish confirmed breaches from uncertain indicators, and preserve auditable evidence. The ten policies are project-defined because the challenge supplies no policy catalogue or event schema.

## 2. Solution Approach with use case
An operator supplies ordered transcript JSON/JSONL and optionally a separate backend-event stream. Validation rejects malformed records. Rules, temporal state and semantic classifiers detect risk; evidence is merged by policy and turn. A protected disclosure before identity verification yields FAIL when confirmed by an event; suspicious wording alone yields REVIEW. PASS means no detected finding, not certified safety. Persist results and route uncertain cases for human review. Deterministic confirmation avoids treating classifier scores as proof.

## 3. User Interface Design
An optional local Streamlit interface provides live auditing, batch upload, policy catalogue, verdict filters, evidence inspection, exports and historical benchmark charts. Its database is session-local; uploaded events are simulated. The candidate reports successful local Phase 7 operation; no automated browser test is claimed.

## 4. System Architecture & Technical Approach
Python modules separate schema validation, policy metadata, lexical normalization, finite-state verification, inference, evidence fusion and persistence. Boolean permissions track identity, consent and commitment; escalation remains pending until completion. Eight independent binary logistic regressions use word/character TF-IDF; vectorized scores are sigmoid(XWᵀ+b). Validation-selected thresholds prioritize recall using F2. Adjacent-turn cues supplement classification. A bounded FIFO thread pool feeds a single SQLite WAL writer; SHA-256 fingerprints and revision hashes support immutable, idempotent storage.

## 5. Invariants, Concurrency & Edge Conditions
Transcript text cannot grant permissions. Events apply after their indexed turn; ambiguous boundaries are rejected. Revocation clears relevant permissions. Confirmed findings dominate REVIEW; inference exceptions trigger REVIEW unless FAIL already applies. Unique call IDs prevent duplicate inserts; changed inputs/revisions cannot overwrite results. Tests cover spoofing, late verification, Unicode obfuscation, malformed records, conflicting replay, bounded queues and evidence fusion. No authenticated production event adapter or live audio ingestion is provided.

## 6. Empirical Benchmarks & Performance Metrics
Historical Phase 6 Windows 11, Python 3.13.7 x64, 12 logical CPUs, SQLite WAL, one worker: 100,000 short synthetic calls stored in 398.03s (251.24/s), P50/P95/P99 upper buckets 16/18/23ms, peak RSS 117.42 MiB, CPU 280.30s. Replay recognized 100,000 duplicates in 10.26s with zero inserts and unchanged database integrity. Long/malformed workload stored 90 and rejected 10 at 24.74 stored/s. Worker sweep favored one worker. On 22 synthetic adversarial examples, improved semantic micro precision/recall/F1 were 83.33/93.75/88.24%, versus baseline F1 75.86%; safe-example false-positive rate 50%. These small hand-authored English datasets do not establish production accuracy. See docs for raw measurements and final regression results.

## 7. Trade-Off Analysis & Scalability Limits
Bounded queues trade parallelism for predictable memory. Single-worker throughput exceeded the 10× average target (11.57/s) on tested data, but burst capacity is unproven. Profiling identifies TF-IDF transforms on long calls; synchronous SQLite commits and FIFO waiting are further bottlenecks. At larger scale, partition by call ID, use durable ingestion, independent inference workers and transactional partitioned storage. Add authenticated events, representative multilingual data and calibrated review thresholds before production. Dashboard scans are intended for small demos.

## 8. AI Assistance Audit Log
ChatGPT GPT-6.2 assisted architecture, implementation, synthetic data and tests. AI-generated Windows profiling omitted GetProcessMemoryInfo argument types; a 64-bit process handle overflowed during tests. Diagnosis from the candidate's traceback identified ctypes default integer conversion. Explicit HANDLE, pointer and DWORD signatures corrected it; the candidate's subsequent benchmark completed with numerical memory readings. Another experiment changed source mid-run, invalidating replay revision; a frozen Windows rerun verified 100,000 duplicates. See docs/AI_AUDIT_LOG.md for details. Candidate must independently understand and defend the implementation.
