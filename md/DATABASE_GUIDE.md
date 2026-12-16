# Database operations

The API and workers run checksummed SQL migrations on startup. Migration 0002
adds offline scoring jobs, pinned manifests and report idempotency requests.
Back up before an upgrade. `qa_postgres.py` passed on PostgreSQL 17.6 with
four concurrent workers and a separate database restore. The Compose volume
persists by default. Retention and multi-release upgrade drills remain open.
