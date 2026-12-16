# TaoForge execution progress

## Transaction ticket slice · 16 December 2026

Added `TransactionTicket.tsx` and connected it to the real Substrate transfer
receipt. A ticket is rendered only after finalized dispatch success and includes
the actual extrinsic hash, finalized block, sender, recipient, network and
events. Print and SVG image export are available, with a responsive mobile
layout and print stylesheet. Typecheck and production build passed; deployed
as commit `ce865c7`. PDF export, persistent Ticket Vault records, and live
authorized acceptance remain incomplete.

## Current resumption checkpoint · 16 December 2026

Final update: the contrast-corrected web image built and deployed, `node qa_accessibility.cjs` passed all 12 route/viewport checks, `node qa_controls.cjs` passed again, and the finished landing page was visually inspected in the in-app browser. Final network-enabled `python qa_post_audit.py` passed controlled scoring/PDF, public testnet, simulated wallets and queue/worker restart. Continue with the unimplemented CoPay payment architecture, research history, general external validator adapters and historical executable restoration.

Cursor deployment fix: final browser asset probe found `/cursor.svg` returning 404. `Dockerfile.web` now copies `public/` into the runtime stage. Rebuild/deploy passed; `/cursor.svg` returned `200 image/svg+xml` and full deployed `qa_controls.cjs` passed again with its new asset assertion. This is the actual final deployed state.

Docker Desktop recovered. Rebuilt API, worker and web, retaining the existing PostgreSQL password, volume `taoforgeaccept_pgdata` and 30 report records. All four services healthy on port 13001. Deployed Chrome `node qa_controls.cjs` passed PDF rendering/zoom, CoPay catalog/quote, 20 routes, scoring/replay and mobile testnet discovery. `pytest -q` passed 50 tests. `qa_sandbox.py` and `qa_offline.py` passed. The latest user-directed palette/cursor update replaced violet UI accents with accessible red, made primary buttons black, and added `public/cursor.svg`. The first accessibility run found contrast failure; light red was darkened to `#b91c24`. The web rebuild and final accessibility rerun are the next required verification. `qa_post_audit.py` failed in the local Next dev harness due OneDrive `.next/dev` EPERM; the deployed suite passed. CoPay paid fetch, research agent, external adapter generalization and historical executable restoration remain incomplete. Do not claim 100%.

## Current checkpoint · 16 December 2026

The landing preview navigation defect is fixed. `node qa_controls.cjs` passed
all nine preview routes, eleven workspace routes, local scoring, replay,
reports, public testnet discovery and mobile menu. The in-app PDF iframe was
blank; `app/PdfPreview.tsx` now renders the actual PDF through PDF.js with
page/zoom controls. `reporting.py` now generates a structured two-page PDF;
`qa_report_content.py` extracted all required sections from synthetic and
controlled validator examples. `python qa_post_audit.py` passed after the
viewer refactor, including mobile PDF preview and zoom. `pytest -q` passed 40
tests before CoPay additions.

CoPay was absent. Verified the public GitHub gateway source and testnet API.
Added read-only catalog, validated quotes, account/books and hosted MCP tool
discovery in `copay_client.py`, API routes, and `app/CoPayPanel.tsx`. Payment
remains disabled. `test_copay.py` passed 10 tests; `qa_copay_live.py` read 45
resources, two quote rails, five MCP tools and public statistics without
payment. Frontend typecheck passed. The newest CoPay UI/PDF zoom Docker build
was interrupted when Docker Desktop's Linux pipe disappeared. Existing
container status is unverified. Next: restart Docker Desktop, rebuild API/web,
preserve the existing PostgreSQL password and data, run `qa_controls.cjs` and
in-app browser checks, then update the consolidated report and required
`TAOFORGE_100_PERCENT_COMPLETION_REPORT.md` honestly. CoPay paid fetch,
research agent and x402 remain incomplete and require separate authorization.

## Acceptance run · 16 December 2026

Rechecked the repository and the previous 54-capability baseline. The initial
suite passed 36 tests. Docker Desktop started. Its first probe failed the
three resource assertions because this machine uses cgroup v1. Added v1 and
v2 checks and bounded enforcement tests. Legacy password identities now exclude
wallet namespaces. Existing ambiguous records are preserved and access blocked.
Worker changes include lease renewal, drain on shutdown and bounded retries.

The local Docker isolation probe now passes cgroup v1 and cgroup v2 resource
checks, network and filesystem restrictions, oversized and malformed output,
memory and process pressure, timeouts and cancellation. Two disposable
operator-approved images scored offline, saved results and replayed the older
version. PostgreSQL 17.6 concurrency and restore passed. The full Python suite
passed 40 tests and contract execution passed three tests. The Chrome workflow
passed after the wallet updates. A separate Compose project started on port
13001 because port 3000 was occupied by the existing TaoForge app. One
accessibility check found low contrast on the landing page, which was fixed.
The final container rebuild and accessibility rerun passed. All four Compose
services were healthy. A live testnet metagraph read returned 256 neurons at
finalized block 8670707 through Docker. The 54-capability estimate is now
75.0% implemented and 50.0% verified after local baseline commit 503fec3.
Current remaining work appears in MISSING_FEATURES.md.

## Post-audit repair checkpoint · 16 December 2026

Baseline was 54 capabilities, 60.2% implementation and 38.9% verified. Earlier
work delivered the branded UI, public discovery, wallet challenges, bundled
scoring, reports, durable SQLite queue and a read-only SDK adapter.

### Completed this pass

- P0: pinned Linux SDK image dependencies and added dependency health reporting.
  Clean Linux API reads passed on Finney and testnet. Docker image execution
  remains unverified because the Docker engine is unavailable.
- P0: fixed mobile report/table layout. Chrome completed the controlled workflow,
  PDF preview/download, reload and 390 px overflow check.
- P0/P1: added supervised bundled scoring with deadline, cancellation, fenced
  commits and persistent job events. Added content-addressed declarative scoring
  policies and replay integrity checks. Existing records without archived
  policies retain their original fingerprint checks.
- P0/P1: added an operator-only OCI runner, manifest catalog and trusted isolation
  probe. External execution remains disabled pending real isolation acceptance.
- P2: added finalized hyperparameter, weight, bond, stake, delegation and role
  reads, snapshot comparison and read-only testnet inclusion checks. Added
  provider research endpoints and pagination. No transactions were submitted.
- P3: added account-change/disconnect handling and Base canonical/finality
  checks. Live TaoStats, actual extensions and Base receipts require operator
  access and remain unverified.
- P4: added checksummed migration baseline, request metrics, worker heartbeat,
  SQLite backup helper and PostgreSQL 17 isolated acceptance script. PostgreSQL
  migrations, four concurrent unique runs and separate backup restore passed.

### Verification and next action

See FEATURE_TEST_RESULTS.md for the final command results. The final regression
suite passed 36 tests, the production build passed, and the Chrome acceptance
suite passed after fixing the Windows heartbeat path. A supervised worker crash
test recovered one run without duplication. Live read-only SDK requests passed
through a local API on Finney and testnet. PostgreSQL concurrency and restore
passed on an isolated PostgreSQL 17.6 cluster.

The regenerated audit estimates 69.4% implementation and 44.4% verified across
54 equally weighted capabilities. These estimates include historical evidence
for unchanged capabilities.

Remaining work includes Docker Compose execution and OCI security acceptance,
external executable adapter dispatch, historic interpreter restoration,
retention, live provider and real wallet tests, full dispatch/plan matching for
testnet receipts, Base operator-approved deployment/receipt verification,
remote Actions and broad accessibility/load testing. Keep external execution
disabled. No financial transactions or external deployments are authorized here.

### Next action

On a host with a working Docker engine, run Compose and the trusted OCI
isolation probe. Keep external execution disabled until the security acceptance
criteria and review pass. Then obtain operator-provided access for live TaoStats,
wallet-extension and authorized Base receipt testing. See MISSING_FEATURES.md
for the remaining priorities.

## P0 production-readiness pass · 16 December 2026

Implemented repository-controlled transaction persistence foundations:

- Added checksummed migration `0003_transaction_lifecycle.json` for intents,
  submissions, events, receipts and audit records.
- Added authenticated, workspace-scoped APIs for idempotent intent creation,
  submission recording, receipt/event persistence, detail retrieval and history.
- Added duplicate-submission protection and receipt-before-submission checks.
- Added explicit `/api/ready` readiness reporting with database and worker
  heartbeat status, plus configurable CORS middleware.
- Made the frontend demo fallback visibly identify itself as non-persistent when
  the production API origin is not configured.

Verification: `.venv\\Scripts\\python.exe -m pytest -q backend` passed 52 tests.
`python -m py_compile backend/api.py` passed. A genuine funded wallet approval,
hosted API credentials and production deployment remain external blockers; no
transaction was signed or broadcast during this pass.
