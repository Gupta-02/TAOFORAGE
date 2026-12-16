# TaoForge independent development progress report

**Audit date** 15 December 2026  
**Verdict** **CORE INTEGRATIONS INCOMPLETE**  
**Scores** **60.2% implementation**, **38.9% verified** across 54 equally weighted capabilities.  
**Inventory** 21 completed and verified, 19 partial, 2 implemented without current acceptance evidence, 12 missing. Partial capabilities can also have untested parts.

The local product demonstrates versioned scoring regressions, evidence export, signed workspace access and Bittensor subnet discovery. Live Bittensor SDK testnet metagraph and balance reads also worked from isolated Ubuntu/WSL. This does not establish transaction execution, live TaoStats enrichment, production isolation or container readiness. A browser test reproduced a mobile Reports layout failure.

## 1. Project and architecture

TaoForge is a developer tool for examining how controlled changes in miner observations affect validator scoring. It provides a public subnet explorer and a separate signed or guest workspace for assessments, findings, replay, mitigation and reporting. Chain metadata provides provenance for an assessment. The scoring path runs a bundled adapter with controlled inputs.

| Layer | Repository paths and behavior |
|---|---|
| Frontend | `app/` contains Next.js App Router pages using React, TypeScript, Tailwind/PostCSS, Lucide and Recharts. Public routes are `/` and `/subnets`. Eleven workspace sections render through `app/workspace/[section]/page.tsx` and the shared `app/Workspace.tsx`. `next.config.mjs` proxies the versioned API. |
| Backend | `api.py` provides FastAPI routes, OpenAPI, Pydantic input validation and SQLAlchemy session and workspace scoping. `assessment_worker.py` polls the SQL job table and uses claims and leases. `request_limits.py` uses durable SQL counters. |
| Database | SQLite is the local default. SQLAlchemy tables include accounts, sessions, records, workspaces, memberships, registered subnets, findings, adapter bindings, jobs, wallet challenges, chain snapshots and rate buckets. `records` stores JSON for runs, audit notes, mitigation, replay and reports. PostgreSQL is configured in Compose. Redis is absent. |
| Chain | `subnet_catalog.py` queries finalized chain state directly over WebSocket. `bittensor_chain.py` is an optional Bittensor SDK 11.3.11 adapter for finalized metagraph and balance reads. `testnet_registration.py` prepares a testnet hotkey registration command. |
| Providers | `taostats_client.py` is a separate optional authenticated HTTP reader. `base_attestation.py`, `app/BaseAttestation.tsx` and `contracts/ReportRegistry.sol` provide a Base Sepolia report-hash attestation design. There is no cross-chain bridge. |
| Core | `engine.py`, `trusted_scoring.py`, `provenance.py` and `reporting.py` implement local scoring, fingerprints and export. |
| Tooling | `taoforge.py`, `taoforge_sdk.py`, `pyproject.toml`, `ci_assessment.py` and `.github/workflows/assessment.yml` expose a loopback CLI, small Python client and CI fixture runner. |
| Infrastructure | `compose.yaml`, three Dockerfiles, `.env.example`, requirements files and `DEPLOYMENT_GUIDE.md` define a loopback deployment with separate processes. `qa_*.py`, `qa_wallet.cjs`, `test_*.py` and `contracts/test.cjs` hold verification entry points. |

**Repository baseline.** `git log -3 --oneline` reported that branch `master` has no commits. `git status --short` listed the project as untracked. This audit can attribute functionality to files in the current checkout, but cannot reconstruct authoritative commit history, authorship, or pre-hackathon versus in-event changes.

## 2. What the app provides

- Public marketing, red/orange logo and favicon, public subnet browsing, public balance lookup form, wallet connection and guest ForgeLab entry.
- Workspace navigation for Overview, Subnet Explorer, ForgeLab, Assessments, Vulnerabilities, Replay, Impact, Fix Verification, Reports, Integrations and Settings. Overview and settings are lightweight. There are no independent transaction, staking or miner operations dashboards.
- The public explorer switches Finney, testnet and local discovery. Workspace subnet registration records are local. Saved adapters are selected in ForgeLab. Registered views and public explorer distinguish TaoStats data from chain reads.
- Metagraph detail lists UID, permit, addresses and select scores. It provides a filter, incentive sorting, JSON export and authenticated snapshot history. Some fields are available only in exported JSON. No full weights/bonds or visual cross-block comparison.
- The engine persists controlled evidence, findings, mitigation attempts and exports. Some landing-page values are illustrative. Neither mock provider payloads in tests nor controlled miner scores demonstrate live economic effects.

## 3. Feature implementation matrix

Completed means the bounded capability described in that row has direct test evidence. A partial row may contain verified subfeatures. An untested row has recognizable implementation but lacks a current acceptance run for that capability. A missing row is absent from the scoped product. A dash means no applicable implementation was found.

| ID | Feature | Files | Frontend | Backend | Database | Integration | Implementation Status |
|---|---|---|---|---|---|---|---|
| FE-01 | Landing, branding, marketing navigation | app/page.tsx, Story.tsx, PixelScenes.tsx, ui.tsx | UI present | — | — | REST where applicable | Completed and verified. Wallet/brand browser smoke covers primary entry; marketing content uses sample outputs. |
| FE-02 | Theme selection | app/ui.tsx, app/layout.tsx, app/style.css | UI present | — | — | REST where applicable | Implemented, untested in this audit. Light, dark, system and localStorage; current audit did not rerun theme regression. |
| FE-03 | Overview and settings | app/Workspace.tsx | UI present | — | — | REST where applicable | Partial. Local counts and basic settings; no account preferences, alerts or operational dashboard. |
| FE-04 | Public explorer navigation and search | app/subnets/page.tsx, app/SubnetCatalog.tsx | UI present | — | — | REST where applicable | Completed and verified. Guest browser loads live testnet discovery without a session. Search exists; search behavior was not separately asserted. |
| FE-05 | Assessment pages and reports front-to-back | app/Workspace.tsx, app/Evidence.tsx, app/ReportPanel.tsx | UI present | — | — | REST where applicable | Partial. Desktop reached reports and reloaded PDF. 390 px table overflow failed the Chromium acceptance check. |
| FE-06 | Standalone miner/validator operations, staking, activity and transaction screens | app/workspace-sections.ts, app/ChainMetagraph.tsx | — | — | — | — | Missing. Metagraph table exists separately; no dedicated workflow pages in this scope. |
| BE-01 | REST and OpenAPI | api.py, next.config.mjs | — | Code present | SQL where applicable | REST | Completed and verified. Versioned routes plus compatibility prefix /api; FastAPI test client exercises the API directly. |
| BE-02 | Workspace membership and isolation | api.py, app/WorkspaceSwitcher.tsx | UI present | Code present | SQL where applicable | REST | Completed and verified. Owner/editor/viewer, invite/revoke and scoped reads/mutations; API tests. |
| BE-03 | Persistent drafts, asynchronous jobs and recovery | api.py, assessment_worker.py | — | Code present | SQL where applicable | REST | Partial. Claims, queued cancellation and crash rollback tested; running cancellation and hard timeout absent. |
| BE-04 | Report creation and JSON/PDF download | reporting.py, api.py, app/ReportPanel.tsx | UI present | Code present | SQL where applicable | REST | Completed and verified. Stored reports, download, ownership checks and PDF bytes exercised. |
| BE-05 | TaoForge Python client, CLI and CI | taoforge_sdk.py, taoforge.py, pyproject.toml, .github/workflows/assessment.yml | — | Code present | SQL where applicable | REST | Partial. Loopback API client, argparse and reusable fixture runner; current audit verified help, hosted workflow unverified. |
| DB-01 | SQLite records and restart persistence | api.py, assessment_worker.py | — | Code present | SQL where applicable | SQLAlchemy | Completed and verified. SQLAlchemy records, workspace roles and jobs exercised against test databases. |
| DB-02 | Metagraph snapshot scoping and deduplication | api.py, test_bittensor_chain.py | — | Code present | SQL where applicable | SQLAlchemy | Completed and verified. Authenticated saves, by-network history, duplicate suppression and owner-specific reads tested with fixture. |
| DB-03 | Versioned migrations and retention | api.py | — | — | — | — | Missing. Metadata create_all bootstraps tables; no Alembic, data migration or retention automation. |
| DB-04 | PostgreSQL integration and recovery | compose.yaml, api.py | — | Code present | SQL where applicable | SQLAlchemy | Partial. Driver and configuration present; no verified PostgreSQL database or restore in this audit. |
| BT-01 | Finney finalized discovery | subnet_catalog.py, api.py | — | Code present | Snapshot/local rows where applicable | Subtensor / SDK / local | Completed and verified. Live RPC read and block identification. |
| BT-02 | Public testnet finalized discovery | subnet_catalog.py, app/SubnetCatalog.tsx | UI present | Code present | Snapshot/local rows where applicable | Subtensor / SDK / local | Completed and verified. Live RPC read and browser journey. |
| BT-03 | Local development discovery | subnet_catalog.py, app/SubnetCatalog.tsx | UI present | Code present | Snapshot/local rows where applicable | Subtensor / SDK / local | Partial. Loopback endpoint selectable on public page; connection refused; no local-chain registration. |
| BT-04 | Workspace subnet registration | api.py, app/SubnetCatalog.tsx | UI present | Code present | Snapshot/local rows where applicable | Subtensor / SDK / local | Completed and verified. Local persistence, network identity and duplicate handling verified with fixtures; never an extrinsic. |
| BT-05 | Official SDK adapter, metagraph and balance queries | bittensor_chain.py, requirements-bittensor.txt, app/ChainMetagraph.tsx, app/ChainBalance.tsx | UI present | Code present | Snapshot/local rows where applicable | Subtensor / SDK / local | Partial. Pinned 11.3.11 read a live testnet metagraph and balance under Ubuntu/WSL. Windows API embedded SDK remains unavailable; Finney SDK read not run. |
| BT-06 | Metagraph subset view and JSON export | app/ChainMetagraph.tsx, api.py | UI present | Code present | Snapshot/local rows where applicable | Subtensor / SDK / local | Implemented, untested in this audit. Filter by permit or UID/hotkey, sort incentive, page rows, export and reload saved block; browser interaction unverified. |
| BT-07 | Full subnet owner, hyperparameter and weight/bond intelligence | bittensor_chain.py, subnet_catalog.py | — | Code present | Snapshot/local rows where applicable | Subtensor / SDK / local | Partial. SDK owner/tempo and basic telemetry available by contract; no complete configurable hyperparameter/weights/bonds views. |
| BT-08 | Testnet hotkey registration plan | testnet_registration.py, app/HotkeyPlan.tsx, api.py | UI present | Code present | Snapshot/local rows where applicable | Subtensor / SDK / local | Partial. Capped text plan and public address validation tests pass; CLI execution and receipt unverified. |
| BT-09 | Bittensor write transaction submission / verification | — | — | — | — | — | Missing. No integrated chain signing, broadcasting, tracking or verified extrinsic receipts. |
| BT-10 | Stake, unstake, delegation and full portfolio | app/ChainBalance.tsx | — | — | — | — | Missing. TAO balance lookup is separate; no staking positions, operations or alpha portfolio. |
| TS-01 | Authenticated provider client and filtered reads | taostats_client.py, api.py | — | Code present | — | TaoStats | Partial. Expected v1 payloads, optional server key and projected fields tested via MockTransport; no authenticated live provider pull. |
| TS-02 | Provider cache, timeout and backoff | taostats_client.py, test_taostats.py | — | Code present | — | TaoStats | Completed and verified. Successful-cache reuse, status sanitization and Retry-After tested with HTTP fixtures. |
| TS-03 | Subnet emission history pagination | taostats_client.py, app/TaostatsIntegration.tsx | UI present | Code present | — | TaoStats | Partial. Bounded daily pages and provider timestamp; exact query asserted in tests, live data and browser pagination unverified. |
| TS-04 | Account history, market/trading and detailed validator analytics | — | — | — | — | — | Missing. Overview and metagraph sample exist; no dedicated account/market/dividend history. |
| WA-01 | Injected EVM and native Bittensor authentication | app/WalletConnect.tsx, api.py | UI present | Code present | SQL where applicable | Injected wallet | Completed and verified. EVM disposable signer through browser; native wrapped Sr25519 signed proof through API. No transaction signatures. |
| WA-02 | Guest/legacy login and session disposal | api.py, app/Workspace.tsx | UI present | Code present | SQL where applicable | Injected wallet | Completed and verified. Legacy routes persist; public UI is wallet-first and guest-compatible. Logout and scoped tokens tested. |
| WA-03 | Extension/device compatibility and native key roles | app/WalletConnect.tsx, api.py | UI present | Code present | SQL where applicable | Injected wallet | Partial. Injected EVM and SS58 signing; no signed proof of coldkey/hotkey roles, QR/mobile relay or comprehensive real extension matrix. |
| WA-04 | Smart contract accounts and native advanced crypto | api.py | — | — | — | — | Missing. EOA-style EVM recovery and classic SS58 proofs; no EIP-1271 or composite scheme. |
| EN-01 | Bundled validator versions and fingerprint checks | trusted_scoring.py, provenance.py, api.py | — | Code present | SQL where applicable | Bundled local scorers | Completed and verified. Runs two first-party implementations; binds local adapter release and tracks immutable digest per accepted version at execution. |
| EN-02 | Legacy synthetic fixtures | engine.py, app/Workspace.tsx | UI present | Code present | — | Bundled local scorers | Completed and verified. Three hardcoded classroom observations; intentionally simulated, property-tested. |
| EN-03 | Six controlled scoring strategies and baseline | engine.py, trusted_scoring.py | — | Code present | — | Bundled local scorers | Completed and verified. Executes local v1/v2 scoring over synthetic paired inputs, tested each strategy. |
| EN-04 | Ranking, comparisons and evidence-backed findings | engine.py, api.py, app/FindingRegistry.tsx, app/Evidence.tsx | UI present | Code present | SQL where applicable | Bundled local scorers | Completed and verified. Fixture deltas, rankings, score shares and finding history. No real-world losses or vulnerabilities inferred. |
| EN-05 | Same-fingerprint replay and mitigation | api.py, provenance.py, test_trusted_scoring.py | — | Code present | SQL where applicable | Bundled local scorers | Completed and verified. Replays controlled outputs and verifies registered candidate using observed score excess. |
| EN-06 | Archived historical-engine replay | provenance.py | — | — | — | — | Missing. Mismatch is rejected. No archive artifact selection or historical executor. |
| EN-07 | External validator code and live/historical traffic analysis | trusted_scoring.py | — | — | — | — | Missing. Allowlisted bundled code only; no external code or real validator scoring. |
| SE-01 | Wallet origin, signature and nonce checks | api.py, test_wallet_auth.py | — | Code present | SQL where applicable | Security controls / Base | Completed and verified. Origin, wrong signer, expiry, replay rejection and logout tested. No private keys sent to API. |
| SE-02 | Isolation of untrusted execution | assessment_worker.py, trusted_scoring.py | — | — | — | — | Missing. No external sandbox or enforced CPU, memory, filesystem/network controls. |
| SE-03 | Audit events, rate limits and secret boundaries | api.py, request_limits.py, taostats_client.py | — | Code present | SQL where applicable | Security controls / Base | Partial. Event records and enforced local counters exist; no production key lifecycle, retention, security review or distributed controls. |
| SE-04 | Base Sepolia report receipt verification | app/BaseAttestation.tsx, base_attestation.py, contracts/ReportRegistry.sol | UI present | Code present | — | Security controls / Base | Partial. Signing UI and receipt/event checks implemented; compiler and fixture tests, live deploy/wallet/receipt not verified. |
| TE-01 | API/engine/database/security regression suite | test_*.py | — | Code present | — | Test fixtures / live where noted | Completed and verified. Executable pytest coverage across declared local operations and mocked providers. |
| TE-02 | Browser acceptance suite | qa_wallet.cjs, qa_trusted.py, qa_queue_restart.py | — | Code present | — | Test fixtures / live where noted | Partial. Wallet and queue scripts passed. Trusted assessment script failed the final mobile overflow assertion. |
| TE-03 | SDK/provider/real wallet/transactions end-to-end | qa_bittensor_live.py, test_taostats.py | — | Code present | — | Test fixtures / live where noted | Partial. Live SDK testnet pass from WSL. Real TaoStats response, native extensions, and transactions unverified. |
| TE-04 | Production load, accessibility and concurrency matrix | — | — | — | — | — | Missing. No verified broad load, full accessibility, Postgres concurrency or hard-timeout acceptance suite. |
| DE-01 | Next.js production artifact | package.json, next.config.mjs | — | — | — | Local or Docker | Completed and verified. Production build and bundled TypeScript stage pass. |
| DE-02 | Docker web, API, worker and Postgres orchestration | compose.yaml, Dockerfile.api, Dockerfile.web, Dockerfile.worker | — | Code present | — | Local or Docker | Partial. Compose static validation only, daemon unavailable; optional SDK not included in API image. |
| DE-03 | Observability, secret operations, backup and restore drills | DEPLOYMENT_GUIDE.md, api.py | — | Code present | — | Local or Docker | Partial. Basic log and health checks plus backup instructions; no metrics, alert service or recovery drill. |
| DE-04 | Redis | — | — | — | — | — | Missing. SQL queue instead; Redis excluded from current implementation, no redis service. |
| DO-01 | Local setup, API/contracts and demo documentation | README.md, API_SPECIFICATION.md, VALIDATOR_ADAPTERS.md, HACKATHON_DEMO_GUIDE.md | — | Code present | — | Docs | Partial. Useful local material; some prior pages predate current chain features and lack verified SDK startup steps. |
| DO-02 | Source baseline and versioned submission provenance | Git metadata, IMPLEMENTATION_CHANGELOG.md | — | — | — | — | Missing. Git reports unborn master and untracked files; no commit history to attribute changes independently. |

## 4. Bittensor integration and evidence

| Capability | Exact implementation | Observed verification and limitations |
|---|---|---|
| SDK | `requirements-bittensor.txt`, `bittensor_chain.py` | Pin and runtime check require **11.3.11**. Installed in isolated Ubuntu/WSL with `bittensor-core 0.1.19`. The Windows API virtual environment has no SDK. The Docker API image installs only base requirements. |
| Direct mainnet/testnet reads | `subnet_catalog.py`, `api.py` | Live discovery returned Finney finalized block **9,729,525** with **140** subnets and public testnet **8,667,867** with **728** subnets. The two networks remain separate in storage. |
| Local chain | `subnet_catalog.py`, public `app/SubnetCatalog.tsx` | Configured loopback WebSocket at port 9944. Connection refused. Successful local reads, mutations and runtime compatibility remain unverified. |
| Network health/metadata | `subnet_catalog.py` | Hash, height, source and observed time returned with discovery. The catalog reconnects on a new fetch after backoff and caches snapshots in memory. It has no continuous health monitor or live event feed. Some runtime storage decoding is hand written. |
| SDK metagraph | `bittensor_chain.py`, `api.py`, `app/ChainMetagraph.tsx` | Live SDK read on testnet SN 1 returned **256 neurons**. The test checks network/Netuid and finalized read scope. Weights and bonds stay absent. Mainnet typed metagraph and the Windows UI-to-SDK path were not verified. |
| Validators/miners | `bittensor_chain.py`, `app/ChainMetagraph.tsx` | Neuron records carry public keys, permit, scores and amounts. A missing permit does not establish a miner role. No private validator source, role ownership attestation, operator identity linkage or active live validator scoring. |
| Snapshot storage | `chain_snapshots` in `api.py`, `test_bittensor_chain.py` | Authenticated create/read/list keyed by workspace, network, Netuid and finalized block. Test fixture covers deduplication and isolation. No archive node replay or serialized full runtime state. |
| Wallet ownership | `app/WalletConnect.tsx`, `api.py`, `testnet_registration.py` | SR25519 proof with a wrapped message was verified in API tests. EVM proof was verified via API and browser. The signed SS58 proves control of a key, without classifying it as a coldkey or hotkey. |
| TAO balance | `bittensor_chain.py`, `app/ChainBalance.tsx` | Live SDK testnet balance read at finalized block **8,667,868**. Raw RAO is serialized as an exact decimal string. No alpha portfolio, delegation or stake changes. |
| Emissions and external analytics | `bittensor_chain.py`, `taostats_client.py` | Metagraph rows use unit labels for stake/emission. TaoStats routes use documented provider fields and explicit RAO labels where applicable. Detailed dividend reconciliation and cross-source comparisons were not verified. |
| Registration and transactions | `api.py`, `testnet_registration.py`, `app/HotkeyPlan.tsx` | Prepared a bounded testnet CLI plan in automated tests. No operator signer used, no transaction submitted and no Bittensor extrinsic receipt collected. Transfers, stake, unstake, weights and subnet mutations are absent from the product write path. |
| Assessment provenance | `api.py`, `reporting.py`, `provenance.py` | Tests confirm the saved report carries registered network, Netuid and local scoring scope. A workspace metagraph reference can accompany bound runs. The chain context does not change how scores are computed. |

SDK interfaces were checked against the [official SDK guide](https://www.bittensor.com/docs/sdk) and [Subtensor source documentation](https://github.com/RaoFoundation/subtensor/tree/main/sdk/python). That documentation establishes the API contract. The WSL run is the evidence that the selected read methods actually worked.

## 5. TaoStats integration

`taostats_client.py` targets `https://api.taostats.io/v1` with an unprefixed Authorization header from `TAOSTATS_API_KEY`. The browser calls TaoForge and never receives the provider credential. Redirects are disabled. Timeouts, sanitized failures, a bounded 60-second in-process cache, and Retry-After handling are implemented. There is no durable provider cache or per-tenant upstream budget.

| Provider path | Consumed data and constraints |
|---|---|
| `/subnets/identities`, `/subnets/pools` | Subnet name and identity plus pool snapshot and TAO/alpha metrics. Shown only as Finney provider enrichment. |
| `/subnets/metrics` | Subnet pool emission and available shares. Missing provider fields remain unavailable. |
| `/subnets/metagraph` | Up to 20 neuron rows. Validator permit is reported as given by the provider. |
| `/subnets/history` | Daily historical emission rows. 20 per page, bounded to pages 1–50. The fetched time and provider timestamp are distinct. |
| `/network/stats` | Selected network counts and timestamps. Separate path from chain discovery. |

Request paths, key forwarding, field projection, mock response parsing, page selection, cache reuse and upstream failures were exercised using HTTP fixtures. No authenticated live provider result, account history, market-price time series, validator yield analytics or source reconciliation was verified. The vendor documents the key requirements and history fields. [TaoStats quickstart](https://taostats.io/docs/api-reference/quickstart) · [Subnet history API](https://taostats.io/docs/api-reference/subnets/get-subnets-history)

## 6. Assessment engine and scoring evidence

`trusted_scoring.py` defines a typed Observation and a Validator score contract. Version 1 clamps the supplied metric to 0–100. Version 2 also rejects mismatched query identifiers and caps the score at supplied quality. `engine.py` evaluates eight controlled inputs, records before/after scores, rank and within-run shares, and labels consequences within the fixture. `provenance.py` records versions and hashes the engine and trusted scoring files. Conditional findings preserve the evidence; the same fingerprint is required for replay. Nothing in this audit ran a live external validator scoring program.

| Strategy | What executes | What it does not establish |
|---|---|---|
| Cached response | Trusted scorer executes a stale query ID with a raised observation. Legacy fixture has a fixed score of 96. | Real cache behavior or live miner activity. |
| Response replay | Trusted scorer processes a synthetic prior-round identifier. | Retrieval or playback of past network packets. |
| Predictable query | Trusted scorer receives a controlled predicted identifier. | Actual predictability or entropy of a subnet's queries. |
| Scoring edge case | Trusted scorer receives a controlled metric of 101 and applies its bounds. Legacy boundary-tie observation is fixed at 88. | Exhaustive robustness of production validator code. |
| Metric manipulation | Trusted scorer sees a raised metric with held-constant quality. Legacy quality-mismatch observation is fixed at 82. | Live metric tampering or on-chain impact. |
| Collusion simulation | Two controlled observations change in the same batch and both bundled scorers run. | Coalition behavior on a running subnet. |

The browser trusted journey reached report PDF generation and reload. Its final mobile assertion failed. The API and scoring tests for the controlled cases passed. Historical **run** records persist and are readable. **Cross-revision** execution is not implemented. Candidate verification tests the selected scenario and does not constitute complete regression assurance.

## 7. What has code but lacks full verification

- Browser-level metagraph loading, permit filters, sorting, history and download against the actual SDK-backed API. Only the read module was verified live in WSL and the route/storage contract with a fixture.
- Public balance UI through the Windows app, native wallet extension interaction, Ed25519 approval flow in a real wallet, account changes and cross-browser extension coverage.
- TaoStats live responses for the service's key and plan, historical paging in the browser, and data discrepancies between TaoStats and a finalized direct read.
- Base Sepolia contract deployment, browser-wallet approval and real matching receipt, although Solidity compiler/ABI and local API coverage exist.
- Hosted GitHub Actions, clean remote deployment, PostgreSQL data migrations/concurrent workers, and production backup restoration. Python CLI help does not prove a complete operational CLI workflow.
- Fresh theme testing, every form/URL, accessibility, performance and broad responsive acceptance. A specific Reports overflow was reproduced.

## 8. Partials and acceptance criteria

| Area | Current useful behavior | Acceptance still needed |
|---|---|---|
| Developer chain explorer | Live public catalog, finalized testnet SDK reads, bounded view and export code | Run API/UI with SDK installed on the deployment target. Verify mainnet/testnet isolation, local node success, typed schema compatibility, weights/bonds where supported, route/browser export, and historical comparisons. |
| Wallet identity | Signed login and per-account sessions, guest/public modes | Demonstrate real supported extensions, account changes/disconnection, approved identity recovery and intended role semantics. Document which wallets are supported. |
| Scoring and jobs | Bundled fixture evidence, same-revision replay, durable queue, crash rollback | Verify safe external execution before accepting source, pin historical artifacts, and enforce running cancellation, deadlines and resource quotas. |
| Data and reporting | SQL persistence, snapshots, JSON/PDF, isolated state | Add migrations and retention. Pass mobile layout checks and backup/restore with a production database. |
| Deployment and chain operations | Local processes, Compose config, prepared registration and Base contract | Run Compose end-to-end, test monitored restart, and verify any chain write on testnet with explicit operator approval, bounded policy and mined/finalized outcome. |

## 9. Missing scope

- Application-controlled testnet transfer, add/remove stake, set weights, subnet administration, extrinsic status/history, fee quotes, and transactional policy enforcement for submitted writes.
- Full balances/alpha portfolio, delegation positions, trading history, live account activity, validator yield history and full metagraph weights/bonds and historical comparisons.
- External scoring code sandbox, workload isolation proof, immutable archived engine replay, production live validator scoring pipeline, and authorized historical traffic ingestion.
- Database migration tooling, retention scheduler, production secrets/API-key lifecycle, distributed observability/alerts, production recovery drills and verified deployment. Redis is absent and not required for the current SQL queue.
- Comprehensive wallet compatibility and accessibility/load/security acceptance suites.

## 10. Test execution report

Commands ran from the repository unless otherwise stated. Browser checks used a temporary SQLite database and isolated local web/API processes. No live transaction or credentialed user-wallet interaction was part of this audit.

| Exact command | Result | What it verified / warnings |
|---|---|---|
| `.\.venv\Scripts\python.exe -m pytest -q` | **28 passed**, 0 failed, 0 skipped | Includes API/SQLite tests, signed proof and access checks, metagraph fixture serialization and snapshots, provider fixtures, scoring and worker crash recovery. One Starlette deprecation warning for httpx TestClient. |
| `npm.cmd run build` | Exit 0 | Webpack production generation, all 16 generated entries and embedded type checking. Next.js warned about an unrelated lockfile outside the repository. |
| `& .\node_modules\.bin\tsc.cmd --noEmit --incremental false` | Exit 0 | Standalone TypeScript compiler pass. |
| `node qa_wallet.cjs` | Exit 0 | Chrome reached live testnet discovery with no session, discovered two disposable EVM test providers, verified a signature and loaded the workspace. Shared red/orange logo was checked. |
| `python qa_trusted.py` | **Exit 1** | Desktop flow reached persisted PDF and reload. At a 390 px viewport, report TABLE reached x=473 and triggered `AssertionError: Mobile horizontal overflow`. |
| `python qa_queue_restart.py` | Exit 0 | Chrome queued while worker was offline, kept work after reload and displayed both completed runs after a fresh worker process started. |
| `wsl.exe -d Ubuntu -- /tmp/taoforge-sdk-check/bin/python qa_bittensor_live.py --require-sdk` | Exit 0, local node unavailable | Finney and public testnet direct discovery, SDK testnet metagraph **256 neurons**, SDK testnet balance. The optional local check logged ConnectionRefusedError and continued. |
| `node --test contracts/test.cjs` | 1 passed, 0 failed | Solidity compilation and ABI validation. No deployed contract or real receipt checked. |
| `.\.venv\Scripts\python.exe taoforge.py --help` | Exit 0 | CLI entry point and command registration. No state-changing CLI command run. |
| `.\.venv\Scripts\python.exe ci_assessment.py --max-excess 30 --output artifacts/audit-ci-30.json` | Exit 0 | Local CI pipeline exported JSON. Observed excess 28 passed threshold 30. |
| `.\.venv\Scripts\python.exe ci_assessment.py --max-excess 0 --output artifacts/audit-ci-0.json` | Expected exit 2 | The same observed excess failed the deliberately strict threshold. JSON still exported. |
| `docker compose config --quiet` with disposable `TAOFORGE_DB_PASSWORD` | Exit 0 | Compose interpolation and static validation only. |
| `docker info --format '{{.OSType}}'` | Failed | Docker Desktop Linux engine pipe unavailable. PostgreSQL deployment and container runtime tests could not run here. |
| `.\.venv\Scripts\python.exe -m pip show bittensor` | No package in Windows venv | Linux wheel worked in isolated WSL. Windows dependency build had previously failed at MSVC link.exe in the current integration work. |
| `git status --short`, `git log -3 --oneline` | Status listed untracked files. Log failed. | Unborn master branch. No commit-based audit or change attribution. |

Representative output:

```text
28 passed, 1 warning
finney: finalized block 9729525, 140 subnets
test: finalized block 8667867, 728 subnets
Local development node unavailable.
SDK testnet: 256 neurons; balance read at finalized block 8667868.
AUDIT qa_wallet.cjs exit=0
AUDIT qa_trusted.py exit=1
AUDIT qa_queue_restart.py exit=0
```

The earlier repository test notes were treated as context. The counts and verdict above are based on commands run in this audit or the immediately preceding integration validation against the current source. The audit did not edit application source.

## 11. Bugs, risks and blockers

| Severity | Location and reproduction | Impact |
|---|---|---|
| High | On Chrome, run `python qa_trusted.py` against an isolated server. The final snapshot shows `TABLE` x=473 at viewport 390. See `app/ReportPanel.tsx` and workspace table CSS. | Reports mobile acceptance fails. |
| High | Launch the Windows venv API without installing the pinned package; GET `/api/v1/chain/test/subnets/1/metagraph`. The code raises 503 unless 11.3.11 is available. `Dockerfile.api` also lacks optional SDK dependencies. | Default Windows/Compose runtime cannot be credited for the typed chain flow. |
| High | Run `docker info`; Linux pipe unavailable. Inspect `api.py` for `create_all` and compare `compose.yaml`. | Production database upgrade, backup and worker behavior unverified. |
| High | Inspect `assessment_worker.py` and `trusted_scoring.py`. No external code runner or resource/timeout boundaries. | The current worker should only accept bounded bundled code. |
| Medium | Inspect `taostats_client.py` and run provider fixtures. No live key is supplied to the audit. | Live entitlement, response shape and practical quota remain unverified. |
| Medium | Inspect `SubnetCatalog.tsx` and test loopback development chain. Check `testnet_registration.py` before running operator CLI. | Local network was unavailable. Plan output should not be regarded as successful registration, fee quote or extrinsic. |
| Medium | Inspect `api.py` queue and synchronous draft routes. Queue deduplication is verified for the queued path. Run ownership and uniqueness across simultaneous use of both endpoints were not separately asserted. | Potential duplicate work via mixed execution paths, pending a concurrency test. |
| Medium | Inspect `base_attestation.py`: receipt inclusion is stored as mined and no finality-depth verification is shown. | A receipt does not independently establish finalized attestation. |
| Medium | Run `git log -3 --oneline`. | No tracked release or timeline evidence for submission or safe change attribution. |
| Low | `next build` emits external lockfile warning; pytest emits TestClient deprecation warning. | Reproducibility check and dependency maintenance needed. |

## 12. Completion calculation

The 54 rows in Section 3 are the denominator. A completed and verified row contributes **1** implementation and **1** verified point. A fully recognizable but untested row contributes **1** implementation and **0** verified points. A partial row contributes **0.5** implementation and **0** verified points, even if a subpart passed. A missing row contributes **0** to both. Each feature belongs to one area for scoring; the overall score is weighted by row count. These are audit estimates, not code coverage or historical percentages.

| Area | Features | Implementation | Verified |
|---|---:|---:|---:|
| Frontend | 6 | 66.7% | 33.3% |
| Backend | 5 | 80.0% | 60.0% |
| Database | 4 | 62.5% | 50.0% |
| Bittensor integration | 10 | 60.0% | 30.0% |
| TaoStats integration | 4 | 50.0% | 25.0% |
| Wallet integration | 4 | 62.5% | 50.0% |
| Core engine | 7 | 71.4% | 71.4% |
| Security | 4 | 50.0% | 25.0% |
| Testing | 4 | 50.0% | 25.0% |
| Deployment | 4 | 50.0% | 25.0% |
| Documentation | 2 | 25.0% | 0.0% |

- **Implementation** = (21 + 2 + 0.5 × 19) ÷ 54 = **60.2%**.
- **Verified** = 21 ÷ 54 = **38.9%**.
- **Disjoint feature counts** = **54 total**, **21 completed and verified**, **19 partial**, **2 implemented but untested**, **12 missing**. The count “2 untested” excludes partially tested rows. 

## 13. Prioritized development checklist

| ID | Priority | Remaining task and current state | Files/dependencies | Acceptance |
|---|---|---|---|---|
| NEXT-01 | P0 | Implement and verify external validator isolation; current engine accepts bundled scorers only. | `assessment_worker.py`, vetted isolation runtime | CPU/RAM/time limits and denied network/filesystem demonstrably enforced. |
| NEXT-02 | P0 | Ship a compatible official SDK app runtime; isolated WSL reads passed but default API lacks SDK. | `Dockerfile.api`, `requirements-bittensor.txt`, `bittensor_chain.py` | Fresh app serves live testnet and Finney metagraph/balance through the browser. |
| NEXT-03 | P0 | Establish a tracked release baseline. Repository has no commits. | Git, release notes, manifest | Clean checkout reproducibly builds and shows dated pre-existing and new work. |
| NEXT-04 | P1 | Add approved adapter artifacts, per-run historical provenance and cross-version replay. | `trusted_scoring.py`, `provenance.py`, database | Restore a pinned previous version and reproduce results from recorded evidence. |
| NEXT-05 | P1 | Harden worker runtime and duplicate-work boundaries. | `assessment_worker.py`, `api.py`, test databases | PostgreSQL parallel queue, running timeout/cancel, and simultaneous sync/queue paths pass safe recovery tests. |
| NEXT-06 | P1 | Complete subnet and metagraph intelligence. | `bittensor_chain.py`, `app/ChainMetagraph.tsx`, live archives | Browser delivers search/sort/export/history and explicit unavailable fields. |
| NEXT-07 | P2 | Verify real TaoStats data and entitlement. | `taostats_client.py`, operator-provided scoped key | Live data, timestamps, daily pages and rate-limit/error cases confirmed without exposing key. |
| NEXT-08 | P2 | Verify operator-approved transaction lifecycle and real wallet compatibility. | `testnet_registration.py`, `app/WalletConnect.tsx`, funded testnet account, deployed Base registry if applicable | Testnet-only action shows cost and limits before approval, and persisted receipt proves outcome. |
| NEXT-09 | P3 | Validate production deployment, migrations and backups. | Docker engine, Compose, PostgreSQL, deployment docs | Fresh deployment, tested data migration, health checks, restart and full restore succeed. |
| NEXT-10 | P4 | Repair the mobile Reports overflow and test accessibility. | `app/ReportPanel.tsx`, `app/style.css`, `qa_trusted.py` | Browser suite passes at 390 px with keyboard navigation and no horizontal viewport overflow. |

## 14. Final verdict

The current source contains a working local assessment pipeline, tested wallet proof logic, public chain discovery, SDK-backed testnet reads verified under WSL, a durable SQLite queue and PDF/JSON output. It also contains incomplete chain-analytics views and an optional Base attestation path without a verified live deployment. Legacy fixture charts and miner-score inputs are simulated. The controlled engine really executes the bundled scorer, which is a narrower claim than live validator analysis. TaoStats client behavior is verified with HTTP fixtures and has no authenticated live result in this audit.

The app is suitable for a **bounded desktop demo** showing public discovery, a controlled scoring result, replay, mitigation and report output, with limits disclosed. Full demo acceptance remains incomplete due to the mobile failure and environment-sensitive integrations. Production readiness and 100% implementation are unsupported.

**CORE INTEGRATIONS INCOMPLETE.**
