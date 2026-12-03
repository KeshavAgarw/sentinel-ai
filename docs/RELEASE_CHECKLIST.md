# Release checklist — complete before submission

- [ ] Fill candidate name, institution, roll number and GitHub URL in SUBMISSION.md.
- [ ] Run `python -m unittest discover -s tests -v` on Windows; expect 80 tests.
- [ ] Verify safe/unsafe CLI samples and dashboard on the final release.
- [ ] With Docker Desktop running, time `docker build -t sentinel-ai . && docker run --rm sentinel-ai` in PowerShell 7 or cmd. Confirm cold build + sample run under 180 seconds; no such guarantee is made here.
- [ ] Run `docker run --rm sentinel-ai python -m unittest discover -s tests -v`.
- [ ] For optional UI lock, create a clean Python 3.13.7 virtual environment, install requirements-dashboard.txt, run `python -m pip check`, then `python -m pip freeze > requirements-dashboard-lock.txt` (use cmd or PowerShell 7 UTF-8 output). Verify clean reinstall from the lock. Do not freeze a shared development environment.
- [ ] Review source and AI audit; be ready to explain every invariant and limitation.
- [ ] Create an empty GitHub repository named sentinel-ai, public or grant reviewer access. Do not initialize remote with README.
- [ ] In extracted project root run `git init`, `git add .`, `git commit -m "Implement SentinelAI"`, `git branch -M main`. Inspect `git status` and `git ls-files` for secrets and generated files.
- [ ] Run `git rev-parse HEAD`, enter that implementation SHA in SUBMISSION.md, then `git add SUBMISSION.md` and `git commit -m "Finalize submission metadata"`. The final SHA necessarily differs; submit final SHA separately and explain the self-reference issue to coordinator.
- [ ] `git remote add origin https://github.com/YOUR_USERNAME/sentinel-ai.git` then `git push -u origin main`.
- [ ] `git rev-parse HEAD` and `git ls-remote origin refs/heads/main` must match. Verify reviewer access and submit full name, roll, Problem 4 title, URL, exact final SHA before Sunday 5 PM IST. No later commits.

Core requirements are exact-pinned; optional UI transitive lock, Docker runtime and timing, candidate metadata and remote freeze remain local release gates. Historical benchmarks are retained, not presented as fresh final-release measurements.
