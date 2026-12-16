# TaoForge post-repair test results

## 16 December final gap-closure acceptance

The deployed Chrome suite `node qa_controls.cjs` exited 0 after checking the red accent, black primary buttons, custom cursor, 9 preview routes, 11 workspace routes, CoPay live catalog and quote, PDF canvas and zoom, assessment/replay, testnet discovery and mobile menu. `pytest -q` exited 0 with 50 passed and one deprecation warning. Security and worker regression selection passed 16 tests. `qa_report_content.py` extracted two readable pages for each of two reports. `qa_sandbox.py` passed CPU, memory, PID, network, filesystem, malformed-output, timeout and cancellation checks. `qa_offline.py` passed two isolated scorer versions and old-version replay. Live read-only `qa_copay_live.py` returned 45 resources, two rails and five MCP tools. `npm run typecheck` passed. Production API and web images built, Compose configuration validated, and all four local services were healthy. PostgreSQL retained 30 report rows on the same volume after service recreation.

`python qa_post_audit.py` failed on rerun because OneDrive denied a `.next/dev` manifest rename (`EPERM`), yielding a temporary 500. The deployed Chrome suite passed separately. The first `qa_copay_live.py` attempt was blocked by restricted DNS; the network-enabled rerun passed. The first `qa_accessibility.cjs` run found insufficient contrast for the new red selected navigation/status text at 1440px; the red was darkened and the final rerun is reported below. These failures are retained rather than silently discarded.

Final `node qa_accessibility.cjs`: exit 0, all 12 checks passed on landing, subnet explorer and ForgeLab at 390, 768, 1280 and 1440 pixels. Final `node qa_controls.cjs`: exit 0 after the contrast fix, including the computed red accent, black primary button and custom cursor. The updated app was opened and visually inspected in the in-app browser.

Final `python qa_post_audit.py` with network access: exit 0. Controlled scoring and persisted PDF passed; public testnet, simulated wallet providers, signed login, account-change invalidation and icon passed; Chrome queue outage, reload, worker restart and both completed runs passed. The earlier local EPERM and restricted-network failures remain documented above. Final deployed health: all four Compose services healthy; the PostgreSQL `records` count rose from 30 after restart to 50 after browser acceptance generated additional records.

The final cursor asset check initially found HTTP 404 in the production container even though the CSS referenced it. Root cause: `Dockerfile.web` omitted `public/` from the runtime stage. Added the copy and a regression assertion to `qa_controls.cjs`. Rebuilt/redeployed web, `curl.exe` returned `200 image/svg+xml`, and the full deployed `node qa_controls.cjs` rerun exited 0.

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
| `git commit -m "Establish TaoForge implementation and acceptance baseline"` | Local root commit 503fec3 tracked 151 source and documentation files. No remote push. |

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
