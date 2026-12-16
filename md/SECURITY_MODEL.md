# Security model

## Current controls
- The service binds to loopback. Account sessions expire and PostgreSQL or SQLite store only digests of opaque bearer tokens. Passwords are salted and hashed with scrypt.
- Data queries scope records by authenticated owner. Separate owner checks apply to live subnet registrations, assessment replay, mitigation verification and report exports.
- The database limits auth attempts per operation in fixed one-minute windows. This protects local CPU and persists across process restarts. Limits are installation-wide and are unsuitable as a shared-service abuse policy.
- Finney access uses fixed read-only methods and a fixed endpoint. No wallets or transaction submission. Fixture code accepts bounded data and never imports user-supplied code. PDF text is escaped before rendering.

## Release gates
Browser bearer storage remains exposed to same-origin script execution. Shared deployment requires TLS, hardened session delivery, a content security policy, proxy-safe account and IP quotas, revocation controls, and audited membership roles. Protect the database and backups. Strip credentials from logs. Store scoped API keys as digests and show raw material only at creation. Verify workspace-aware foreign keys, per-operation permissions and isolated job capabilities before introducing execution workers. Never treat chain registration or a saved repository reference as authorization to execute code.
