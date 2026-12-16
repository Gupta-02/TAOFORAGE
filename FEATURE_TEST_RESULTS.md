# TaoForge post-repair test results

16 December 2026, Asia/Calcutta. Commands run locally unless noted.

| Command | Result |
|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q` | 40 passed, 1 Starlette/httpx deprecation warning. |
| `npm.cmd run build` | Passed Next.js 16.5.1 production build and TypeScript checking. Next warned about a package-lock outside the repository. |
| `python qa_post_audit.py` | Passed using the system Python with Playwright and installed Chrome. Controlled assessment, replay, mitigation, persisted PDF preview/download and 390px overflow checks passed. Two simulated EVM providers, signed login, account-change invalidation and icon checks passed. Queue outage/reload/restart displayed both runs. |
| `.\.venv\Scripts\python.exe qa_postgres.py` | Passed on an isolated PostgreSQL 17.6 cluster. Four concurrent jobs produced four unique runs; pg_dump/pg_restore into a separate database preserved the runs. |
| `.\.venv\Scripts\python.exe -m pytest -q test_worker_supervised_crash.py` | Passed. Killed the supervisor while its scoring child was active; a replacement reclaimed the lease and stored one run. |
| `python qa_deployed_chain.py` | Passed in a clean Linux environment with the pinned optional SDK and a running local FastAPI process. Live Finney and testnet SN1 metagraph, balance, hyperparameters, weights, bonds, stake/delegation and identity reads returned data. No transactions were sent. |
| `docker compose config` | Configuration validated with a temporary local password. Initial container startup failed on occupied port 3000. The configurable test port resolved it. |
| `.\.venv\Scripts\python.exe generate_repair_audit.py` | Regenerated the 54-capability audit from the preserved baseline and scoped evidence. |
| `.\.venv\Scripts\python.exe qa_sandbox.py` | Passed on Docker Desktop 28.0.1 using cgroup v1. Confirmed network and filesystem isolation, resource limits, malformed and oversized output, timeout and cancellation. |
| `.\.venv\Scripts\python.exe qa_offline.py` | Passed two disposable OCI scorer versions, signed wallet access, persisted results and older-version replay. |
| `npm.cmd run contract:test` | Three passed, including local EVM deployment, duplicate rejection and event checks. |
| `npm.cmd audit --audit-level=high` | Zero reported vulnerabilities. |
| `docker compose -p taoforgeaccept up --build -d` | API, worker, PostgreSQL and frontend started in a temporary local project. The occupied default port required TAOFORGE_WEB_PORT=13001. |
| `Invoke-RestMethod http://127.0.0.1:13001/api/health` | Compose web proxy returned healthy API with Bittensor SDK 11.3.11 and core 0.1.19 installed. |
| `Invoke-RestMethod http://127.0.0.1:13001/api/v1/chain/test/subnets/1/metagraph` | Live read-only testnet returned 256 neurons at finalized block 8670707 through Docker. |
| `node qa_accessibility.cjs` | Twelve checks passed at 390, 768, 1280 and 1440 pixels on landing, explorer and ForgeLab entry. No horizontal overflow or serious axe violations. |

## Selected final output

```text
40 passed, 1 warning in 65.70s
✓ Compiled successfully in 8.2s
✓ Finished TypeScript in 6.4s
PASS PostgreSQL migrations and concurrent workers: four unique runs
PASS PostgreSQL backup and separate-database restore
Trusted browser workflow passed with controlled scoring and persisted PDF.
PASS: public testnet, two simulated wallet providers, signed login, account-change invalidation and brand icon.
PASS: Chrome queued during worker outage, survived page reload, resumed with a new process, and displayed both completed runs.
```

## Failures and fixes

The first browser invocation used the API virtual environment and failed to import Playwright. The system browser-test Python was used for the rerun. The queue test then exposed a Windows heartbeat path error. The worker now uses the platform temporary directory, and the full browser harness passed on rerun. Docker isolation initially failed CPU, memory and process assertions because the engine exposes cgroup v1. The probe now accepts both cgroup versions and passed bounded stress checks.

An initial live discovery request in the restricted environment failed on network access. The successful read-only checks used network-enabled execution. These checks exercise a local API process, not a deployed container.

## Limits

- TaoStats HTTP fixtures passed in pytest. No authenticated provider key was available for a live test.
- Wallet browser providers were simulated. Actual extension/device switching and native-wallet reconnection were not verified.
- Base receipt validation was tested with HTTP fixtures. No deployment or financial transaction was authorized or performed.
- Testnet inclusion checks do not establish dispatch success or match the submitted call to the prepared plan.
- External validator execution, broad load/accessibility testing, hosted GitHub Actions and multi-release migration drills remain unverified.
- Tests use controlled local scoring policies. Live validator source execution and historical interpreter restoration remain incomplete.
- Local OCI and Compose acceptance does not establish production host readiness. Broad load testing and manual security review remain.
