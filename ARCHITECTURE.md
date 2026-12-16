# TaoForge architecture

## Current implementation update

The SQL queue supports both bundled scoring and operator approved offline OCI
scoring. Offline submissions pin a manifest digest and input fingerprint.
The operator worker resolves the approved registry again before running the
image. It validates bounded score output and persists status with a claim fence.
The original digest is retained for replay. Version 0002 adds offline job,
adapter pin and report idempotency tables. Docker acceptance passed locally.
The older audit paragraphs below record the original design and should be read
as historical context where they conflict with this update.

## Product boundary
TaoForge has two independently labelled paths. Subnet Explorer reads public Finney state at a finalized block and records subnet identity and provenance. ForgeLab evaluates deterministic synthetic scoring fixtures. Chain metadata provides context for an assessment record and does not establish access to a validator's scoring logic.

## Repository audit
- Next App Router, React, Tailwind, Inter, Lucide and Recharts render the marketing page and workspace. The UI uses local synthetic preview data and persisted evidence in workspace views.
- FastAPI owns validation and access checks. SQLAlchemy uses SQLite by default and accepts a PostgreSQL URL. Schema creation is additive at boot and has no migration history.
- Existing account roles are owner and demo. Each user's records act as a personal workspace. The record stream includes synthetic adapters, assessment results, replay, verification, reports and audit entries. There is no team tenancy.
- Finney access is fixed read-only RPC. The SDK v11 migration guide documents typed subnet reads, but native SDK dependencies failed to build on the development machine. Keep the verified RPC path until an SDK provider passes parity tests.
- Audit issues addressed here include reloadable section URLs, inconsistent baseline/run validation, unthrottled session creation, and incorrect theme accent tokens. Remaining debt includes a large workspace component, broadly typed JSON responses, unpaginated account state and incomplete provenance compatibility checks.

## Current service boundaries
| Boundary | Responsibility |
| --- | --- |
| Next App Router | Landing, navigation, dashboard, controls, private PDF preview |
| /api/v1 | Validated account, subnet, synthetic evaluation, replay, verification and report endpoints |
| Finney catalog | Official public RPC, finalized snapshot, bounded timeout, short cache |
| Synthetic evaluator | Trusted fixture inputs only, stable ranking and normalized proposed shares |
| Report renderer | PDF and JSON presentations of an immutable saved evidence snapshot |
| SQLAlchemy | Owner-scoped persistence and durable auth admission counters |

## Target data and execution flow
1. A workspace registers a subnet using network, netuid and chain registration block as its identity. Validator implementation records start as metadata, with immutable source identifiers and an explicit compatibility state.
2. A defensive assessment specification pins dataset content digest, trusted adapter version, evaluator version, seed, and expected score or rank invariants. Imported observations are data with bounded, typed fields.
3. Each execution records immutable baseline and observed scores, quality references, logs, start and finish timestamps and environment identity. Score differences, relative changes, stable ranks and normalized proposed shares are derived from those immutable results. Proposed shares exclude consensus and emissions.
4. The findings service records an invariant violation with observed and expected values, affected component, evidence reference, timestamp, confidence and documented severity policy. Workflow status remains separate from measurement.
5. Replay compares evidence under the original versions. A missing artifact or incompatible version must become an explicit unavailable state. Verification links a new version and repeated evidence to a mitigation attempt. Earlier attempts remain visible.
6. Report versions pin the assessment and selected evidence IDs. Authorization is applied before reads, exports and job creation.

## Build order for remaining foundation
Introduce migration-controlled workspace IDs and membership roles before multi-user operations. Run backfills against copies of existing data and retain legacy IDs. Add durable submissions with transactionally persisted job state and authenticated workers for bounded trusted operations. Keep authorization independent of discovery and queue health. See IMPLEMENTATION_PLAN.md for acceptance gates.
