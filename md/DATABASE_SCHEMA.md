# Database schema

| Table | Key | Current purpose |
| --- | --- | --- |
| accounts | name | Normalized account identity, salted scrypt hash, owner or demo role |
| sessions | digest | Owner and expiry for hashed opaque session tokens |
| records | id | Owner-indexed typed-by-kind JSON snapshots and audit entries |
| registered_subnets | owner, network, netuid | Finney identity, finalized hash, timestamps, tempo and registration block |
| auth_rate_buckets | scope, window | Fixed-window durable login, registration and guest admission counters |

Owner predicates enforce personal-workspace isolation. Startup creates missing tables. Full foreign-key enforcement, migration history and relational execution contracts are pending.

## Target relations
- Users join workspaces through a unique user and workspace membership with scoped role. Workspaces own subnets, validator implementations, dataset versions, API credentials and audit events.
- Validator versions reference implementations and carry immutable source digests. Dataset versions reference validated data and content digests. Miner profiles and strategy versions have explicit versioned identities.
- Assessments reference a workspace subnet, validator version, dataset version and strategy version. Execution rows carry status transitions and timestamps. Miner evaluation rows reference execution and miner profile and are unique by evaluation arm and miner.
- Findings reference execution evidence and an invariant. Replay records link original and replay execution IDs. Mitigations link findings to updated validator versions. Verification executions link mitigation attempts to immutable comparison results.
- Report versions reference a workspace and saved evidence IDs. Store API credential digests only. Index workspace-scoped lists by workspace ID, creation time and ID. Use workspace-aware foreign keys on cross-entity references to prevent linking another tenant's data.
