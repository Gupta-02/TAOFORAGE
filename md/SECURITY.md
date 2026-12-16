# Security acceptance summary

Wallet identities use signed origin-bound challenges and one-time nonces.
Protected records are scoped by workspace. Password registration rejects
wallet identity namespaces. The offline worker enforces image pinning and
validates bounded output. Request limits are durable but deployment-wide.
Secrets belong only in the backend process. See SECURITY_ACCEPTANCE_REPORT.md
for measured acceptance and unresolved target-host and operator checks.
