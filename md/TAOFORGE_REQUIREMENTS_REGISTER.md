# TaoForge requirement register

This register tracks workstreams. The detailed acceptance checklist in the
mandate remains open. Partial evidence does not establish full acceptance.

| ID | Priority | Requirement | Frontend | Backend and storage | Integration | Acceptance procedure and evidence | Status |
|---|---|---|---|---|---|---|---|
| TF-01 | P2 | Landing and responsive navigation | Marketing and workspace routes | N/A | Browser | Exercise routes, keyboard navigation, and mobile layouts. Prior smoke checks in FEATURE_TEST_RESULTS.md. | IMPLEMENTED, TESTING INCOMPLETE |
| TF-02 | P0 | Authentication and workspace isolation | Sign-in, registration, membership | Sessions and workspace roles persisted | REST | Verify expired sessions, workspace isolation and recovery. test_workflows.py covers scope and roles. | PARTIALLY IMPLEMENTED |
| TF-03 | P2 | Dashboard, themes and settings | Dashboard, theme and settings controls | Workspace counts | REST | Check every control, responsive state and persistence. qa.py covers smoke checks. | PARTIALLY IMPLEMENTED |
| TF-04 | P1 | Subnet discovery and registration | Subnet Explorer | Public discovery and local registrations | Bittensor | Discover both networks and reload registered record. Prior qa_finney.py and qa_workflow.py evidence. | IMPLEMENTED, TESTING INCOMPLETE |
| TF-05 | P1 | Validator contract, immutability and provenance | Adapter registration | Bundled source pins and validation | Registry | Register pins, validate, reject changed digest and verify version history. test_trusted_scoring.py covers bundled versions. | PARTIALLY IMPLEMENTED |
| TF-06 | P1 | Controlled baseline and six scoring tests | ForgeLab | Deterministic paired score evidence | Bundled registry | Run each strategy and check evidence and corrected outputs. test_trusted_scoring.py and qa_trusted.py. | COMPLETE AND VERIFIED |
| TF-07 | P1 | Historical traffic and live validator analysis | Pending | Pending real data and adapter integration | Approved inputs | Verify dataset provenance and test boundaries. No recorded acceptance. | NOT IMPLEMENTED |
| TF-08 | P0 | External validator isolation | Dispatch disabled | No external execution path | Isolated runtime | Verify enforced CPU, RAM, timeout, filesystem, network and process restrictions. Docker engine unavailable. | BLOCKED BY EXTERNAL DEPENDENCY |
| TF-09 | P1 | Durable assessment queue | Queue, cancel queued, view result | SQL jobs and worker claims | Worker | test_assessment_worker.py covers duplicate admission, expired claims and ownership. qa_queue_restart.py passed browser reload and separate-process restart. The process-level crash test also verifies one result after scoring and pre-commit crashes on SQLite. Active cancellation, hard timeouts and PostgreSQL crash testing remain open. | PARTIALLY IMPLEMENTED |
| TF-10 | P1 | Finding lifecycle and impact | Findings and comparison pages | Stored evidence, statuses and deduplication | REST | Check search, severity and independent policy criteria. test_workflows.py. | PARTIALLY IMPLEMENTED |
| TF-11 | P1 | Historical replay | Replay page | Fingerprint check and persisted original evidence | Artifact retention pending | Verify same revision and retain results on mismatch. Cross-revision execution unavailable. | PARTIALLY IMPLEMENTED |
| TF-12 | P1 | Mitigation, regression analysis and reports | Candidate and report controls | Persistent verification and PDF/JSON snapshots | REST | Replay original scenario, verify candidate, export both formats and check baseline regressions. Prior trusted browser and API evidence. | PARTIALLY IMPLEMENTED |
| TF-13 | P2 | SDK, CLI and hosted CI | Integration page | Versioned local API client and package | Python and GitHub | Install wheel from a clean environment and exercise commands and automation thresholds. | PARTIALLY IMPLEMENTED |
| TF-14 | P0 | Migrations, API keys, audit, retention and recovery | Partial audit UI | Bootstrap schema and audit records | Database operations | Apply tested migrations, exercise scoped keys, restore a backup and verify retention rules. | PARTIALLY IMPLEMENTED |
| TF-15 | P0 | Container deployment | Web container | API, worker and PostgreSQL Compose services | Docker Desktop Linux engine | Compose config passes. Build, startup, persistent volume and restore smoke tests require a running engine. | BLOCKED BY EXTERNAL DEPENDENCY |
| TF-16 | P2 | Operator-controlled Bittensor transaction | Registration plan | Capped command preparation | Funded testnet signer | Verify planned flags and complete operator-signed testnet flow. | PARTIALLY IMPLEMENTED |
| TF-17 | P2 | Base registry signing and receipt verification | Report attestation control | Receipt and event checks | Configured Sepolia contract and signer | Verify real deployment, wallet signature and mined receipt with operator authorization. Contract compiles. | BLOCKED BY EXTERNAL DEPENDENCY |
| TF-18 | P0 | Full browser acceptance and restart | Actual app | Production build and database | Browser and worker | Run all 20 mandate steps in one clean environment and preserve evidence. Prior smoke checks cover subsets. | PARTIALLY IMPLEMENTED |


