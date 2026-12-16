# TaoForge post-repair progress report

**Implementation 75.0% · Verified 51.9%**

54 capabilities: 28 completed and verified, 1 implemented without current acceptance, 23 partial, 2 missing.

Implementation = (complete + untested + 0.5 × partial) / 54. Verified = complete / 54. Equal capability weights; these are audit estimates, not code coverage. Unchanged bounded capabilities retain evidence from the pre-repair audit.

## Area scores

| Area | Capabilities | Implementation | Verified |
|---|---:|---:|---:|
| Frontend | 6 | 83.3% | 66.7% |
| Backend | 5 | 80.0% | 60.0% |
| Database | 4 | 87.5% | 75.0% |
| Bittensor | 10 | 75.0% | 40.0% |
| TaoStats | 4 | 62.5% | 25.0% |
| Wallet | 4 | 62.5% | 50.0% |
| Core engine | 7 | 85.7% | 71.4% |
| Security | 4 | 75.0% | 50.0% |
| Testing | 4 | 62.5% | 25.0% |
| Deployment | 4 | 62.5% | 50.0% |
| Documentation | 2 | 75.0% | 50.0% |

**Expanded inventory including CoPay, wallets and transactions: 79 capabilities · 62.0% implemented · 39.2% verified.** CoPay adds 3 complete, 3 partial and 4 missing; wallet/transaction expansion adds 0 complete, 8 partial and 7 missing. The preserved 54-capability baseline above remains directly comparable to the 16 December acceptance report.

## Capability matrix

| ID | Capability | Status | Evidence or remaining limitation |
|---|---|---|---|
| FE-01 | Landing, branding, marketing navigation | Completed and verified | Chrome checked landing links, FAQ, workflow tabs and all nine preview buttons. Preview navigation was fixed to open its matching route. |
| FE-02 | Theme selection | Completed and verified | Chrome verified dark, light and system theme controls, persistence after reload, and system-mode response to dark and light OS preferences. |
| FE-03 | Overview and settings | Partial | Partial. Local counts and basic settings; no account preferences, alerts or operational dashboard. |
| FE-04 | Public explorer navigation and search | Completed and verified | Chrome loaded public testnet discovery, filtered an empty search, opened SN1 finalized metagraph and exported JSON. |
| FE-05 | Assessment pages and reports front-to-back | Completed and verified | Chrome controlled workflow, report PDF preview/download, reload and 390px overflow passed. |
| FE-06 | Standalone miner/validator operations, staking, activity and transaction screens | Partial | Embedded stake, role and inclusion views exist. Dedicated operations screens and transaction lifecycle remain incomplete. |
| BE-01 | REST and OpenAPI | Completed and verified | Completed and verified. Versioned routes plus compatibility prefix /api; FastAPI test client exercises the API directly. |
| BE-02 | Workspace membership and isolation | Completed and verified | Completed and verified. Owner/editor/viewer, invite/revoke and scoped reads/mutations; API tests. |
| BE-03 | Persistent drafts, asynchronous jobs and recovery | Partial | Supervised deadlines, cancellation, persistent events and fenced commits added. SQLite supervisor-crash and PostgreSQL concurrent tests passed; active cancellation browser test pending. |
| BE-04 | Report creation and JSON/PDF download | Completed and verified | Completed and verified. Stored reports, download, ownership checks and PDF bytes exercised. |
| BE-05 | TaoForge Python client, CLI and CI | Partial | Partial. Loopback API client, argparse and reusable fixture runner; current audit verified help, hosted workflow unverified. |
| DB-01 | SQLite records and restart persistence | Completed and verified | Completed and verified. SQLAlchemy records, workspace roles and jobs exercised against test databases. |
| DB-02 | Metagraph snapshot scoping and deduplication | Completed and verified | Completed and verified. Authenticated saves, by-network history, duplicate suppression and owner-specific reads tested with fixture. |
| DB-03 | Versioned migrations and retention | Partial | Checksummed baseline migration tested on SQLite and PostgreSQL. Retention and multi-release upgrade drills remain. |
| DB-04 | PostgreSQL integration and recovery | Completed and verified | qa_postgres.py passed on PostgreSQL 17.6 with four unique concurrent runs and pg_dump/pg_restore into a separate database. |
| BT-01 | Finney finalized discovery | Completed and verified | Completed and verified. Live RPC read and block identification. |
| BT-02 | Public testnet finalized discovery | Completed and verified | Completed and verified. Live RPC read and browser journey. |
| BT-03 | Local development discovery | Partial | Partial. Loopback endpoint selectable on public page; connection refused; no local-chain registration. |
| BT-04 | Workspace subnet registration | Completed and verified | Completed and verified. Local persistence, network identity and duplicate handling verified with fixtures; never an extrinsic. |
| BT-05 | Official SDK adapter, metagraph and balance queries | Completed and verified | qa_deployed_chain.py passed real Finney and testnet SDK metagraph and balance requests through a running Linux API. |
| BT-06 | Metagraph subset view and JSON export | Implemented, untested | Implemented, untested in this audit. Filter by permit or UID/hotkey, sort incentive, page rows, export and reload saved block; browser interaction unverified. |
| BT-07 | Full subnet owner, hyperparameter and weight/bond intelligence | Partial | Live finalized hyperparameters, weights and bonds passed on both networks. Snapshot comparison added; full historical/mechanism coverage remains unverified. |
| BT-08 | Testnet hotkey registration plan | Partial | Partial. Capped text plan and public address validation tests pass; CLI execution and receipt unverified. |
| BT-09 | Bittensor write transaction submission / verification | Partial | Testnet plan and finalized extrinsic inclusion check exist. Dispatch success and intended-call matching remain unverified; no signing or submission. |
| BT-10 | Stake, unstake, delegation and full portfolio | Partial | Live SDK stake/delegation reads passed on both networks. Stake/unstake submission and full valuation remain absent. |
| TS-01 | Authenticated provider client and filtered reads | Partial | Partial. Expected v1 payloads, optional server key and projected fields tested via MockTransport; no authenticated live provider pull. |
| TS-02 | Provider cache, timeout and backoff | Completed and verified | Completed and verified. Successful-cache reuse, status sanitization and Retry-After tested with HTTP fixtures. |
| TS-03 | Subnet emission history pagination | Partial | Partial. Bounded daily pages and provider timestamp; exact query asserted in tests, live data and browser pagination unverified. |
| TS-04 | Account history, market/trading and detailed validator analytics | Partial | Account, validator, portfolio, price and trade reads and paging added. HTTP fixtures passed; live key unavailable. |
| WA-01 | Injected EVM and native Bittensor authentication | Completed and verified | Completed and verified. EVM disposable signer through browser; native wrapped Sr25519 signed proof through API. No transaction signatures. |
| WA-02 | Guest/legacy login and session disposal | Completed and verified | Completed and verified. Legacy routes persist; public UI is wallet-first and guest-compatible. Logout and scoped tokens tested. |
| WA-03 | Extension/device compatibility and native key roles | Partial | On-chain roles passed live. Account-change, disconnect and chain-change handling exist. Real extension and device tests remain unverified. |
| WA-04 | Smart contract accounts and native advanced crypto | Missing | Missing. EOA-style EVM recovery and classic SS58 proofs; no EIP-1271 or composite scheme. |
| EN-01 | Bundled validator versions and fingerprint checks | Completed and verified | Completed and verified. Runs two first-party implementations; binds local adapter release and tracks immutable digest per accepted version at execution. |
| EN-02 | Legacy synthetic fixtures | Completed and verified | Completed and verified. Three hardcoded classroom observations; intentionally simulated, property-tested. |
| EN-03 | Six controlled scoring strategies and baseline | Completed and verified | Completed and verified. Executes local v1/v2 scoring over synthetic paired inputs, tested each strategy. |
| EN-04 | Ranking, comparisons and evidence-backed findings | Completed and verified | Completed and verified. Fixture deltas, rankings, score shares and finding history. No real-world losses or vulnerabilities inferred. |
| EN-05 | Same-fingerprint replay and mitigation | Completed and verified | Completed and verified. Replays controlled outputs and verifies registered candidate using observed score excess. |
| EN-06 | Archived historical-engine replay | Partial | Archived declarative policies and original inputs restore with integrity checks. Interpreter changes and legacy missing artifacts cannot be restored. |
| EN-07 | External validator code and live/historical traffic analysis | Partial | Operator-approved OCI images run offline scoring with persisted results and version-pinned replay. Live traffic ingestion and general validator adapters remain incomplete. |
| SE-01 | Wallet origin, signature and nonce checks | Completed and verified | Completed and verified. Origin, wrong signer, expiry, replay rejection and logout tested. No private keys sent to API. |
| SE-02 | Isolation of untrusted execution | Completed and verified | Local OCI isolation passed on Docker Desktop with CPU, RAM, PID, filesystem, network, malformed output, timeout and cancellation checks. Target-host acceptance is separate. |
| SE-03 | Audit events, rate limits and secret boundaries | Partial | Partial. Event records and enforced local counters exist; no production key lifecycle, retention, security review or distributed controls. |
| SE-04 | Base Sepolia report receipt verification | Partial | Receipt checks include canonical block and finalized head, tested with HTTP fixtures. No live deployment or transaction was authorized. |
| TE-01 | API/engine/database/security regression suite | Completed and verified | Completed and verified. Executable pytest coverage across declared local operations and mocked providers. |
| TE-02 | Browser acceptance suite | Partial | Chrome controlled workflow, all preview/workspace navigation, baseline and result controls, report preview/exports, mobile menu, simulated wallet selection, queue restart and live public discovery passed. Full external integration control matrix remains incomplete. |
| TE-03 | SDK/provider/real wallet/transactions end-to-end | Partial | Live Finney and testnet SDK reads passed through a local API. Live TaoStats, actual wallet extensions and transactions remain unverified. |
| TE-04 | Production load, accessibility and concurrency matrix | Partial | PostgreSQL concurrency and SQLite crash tests passed. Chrome overflow and serious accessibility checks passed at 390, 768, 1280 and 1440 pixels on three routes. Broad load coverage remains. |
| DE-01 | Next.js production artifact | Completed and verified | Completed and verified. Production build and bundled TypeScript stage pass. |
| DE-02 | Docker web, API, worker and Postgres orchestration | Completed and verified | Local Docker Compose web, API, worker and PostgreSQL services were healthy on isolated port 13001. Target-host deployment acceptance is separate. |
| DE-03 | Observability, secret operations, backup and restore drills | Partial | PostgreSQL backup/restore passed; process metrics, health and worker heartbeat added. Central monitoring and secret rotation remain. |
| DE-04 | Redis | Missing | Missing. SQL queue instead; Redis excluded from current implementation, no redis service. |
| DO-01 | Local setup, API/contracts and demo documentation | Partial | Partial. Useful local material; some prior pages predate current chain features and lack verified SDK startup steps. |
| DO-02 | Source baseline and versioned submission provenance | Completed and verified | Local root Git commit 503fec3 established a tracked source baseline. There is no configured remote or hosted workflow evidence. |

## CoPay extension

| ID | CoPay capability | Status | Evidence or limitation |
|---|---|---|---|
| CP-01 | Live resource catalog | Completed and verified | Deployed API returned 45 CoPay testnet resources; browser rendered the catalog; CoPay contract tests passed. |
| CP-02 | Resource search and filters | Partial | Search, category filter and 30-item page limit exist; full browser pagination and filter acceptance remain. |
| CP-03 | Validated read-only quotes | Completed and verified | Live testnet returned two payment rails; deployed browser displayed the quote and stated no purchase was made. |
| CP-04 | Public account and ledger view | Partial | Public account read and credit summary work; complete purchase history UI is absent. |
| CP-05 | Public books and MCP discovery | Completed and verified | Live testnet returned public books and five MCP tool definitions; no MCP research execution is claimed. |
| CP-06 | Paid-fetch authorization | Missing | No wallet-signed purchase authorization or spending policy is implemented. |
| CP-07 | Paid fetch execution | Missing | Disabled by default; no payment was made or paid response fetched. |
| CP-08 | Shared-purchase reuse | Missing | Quote describes reuse eligibility but TaoForge does not execute or persist a reuse. |
| CP-09 | Research agent and history | Partial | Authenticated read-only planning searches live catalog, saves free quote provenance, and isolates workspace history. Paid data synthesis and MCP execution remain absent. |
| CP-10 | Payment verification and spending limits | Missing | No x402 verification or local spending ledger is implemented. |

## Wallet and transaction expansion

| ID | Wallet or transaction capability | Status | Evidence or limitation |
|---|---|---|---|
| WX-01 | EVM extension detection and connection | Partial | EIP-6963 and injected-provider flows passed simulations; real extension matrix remains unverified. |
| WX-02 | Bittensor wallet detection and connection | Partial | Injected SS58 wallet path exists; real extension compatibility remains unverified. |
| WX-03 | EVM signature challenge and replay protection | Partial | Challenge/verify tests pass; real wallet signature acceptance remains unverified. |
| WX-04 | Bittensor signature challenge and replay protection | Partial | SS58 challenge/verify exists; real wallet acceptance remains unverified. |
| WX-05 | Account switching, disconnect and reconnection | Partial | Simulated account-change invalidation passed; real device/extension switching remains unverified. |
| WX-06 | TAO/alpha balance and portfolio | Partial | Read-only chain views exist; complete multi-account portfolio UI and history remain. |
| TX-01 | TAO transfer lifecycle | Missing | No wallet-side signing, broadcast and verified receipt workflow. |
| TX-02 | Stake lifecycle | Missing | Read-only stake data exists; no signed stake transaction flow. |
| TX-03 | Unstake lifecycle | Missing | No signed unstake transaction flow. |
| TX-04 | Delegate lifecycle | Missing | Read-only delegation data exists; no signed delegate transaction flow. |
| TX-05 | Undelegate lifecycle | Missing | No signed undelegate transaction flow. |
| TX-06 | Subnet alpha operations | Missing | No complete signed alpha operation workflow. |
| TX-07 | Registration and validator operations | Partial | Testnet registration plans and inclusion reads exist; signing, dispatch matching and verified completion remain. |
| TX-08 | Weight-setting operations | Missing | No approved signed weight-setting flow. |
| TX-09 | Base Sepolia report attestation | Partial | Preparation and receipt fixtures exist; live deployment and authorized transaction remain unverified. |

## Evidence and scope

See [test results](FEATURE_TEST_RESULTS.md) for commands, failures and limits. The preserved [pre-repair audit](TAOFORGE_PRE_REPAIR_AUDIT.md) contains the original inventory. Live chain reads are read-only. Controlled scoring uses bundled policies. External execution is disabled until target-host isolation acceptance. No financial transactions or external deployments were performed.
