# Deployment and recovery

For local setup see the README. The API defaults to SQLite. For Compose, set a
generated URL-safe `TAOFORGE_DB_PASSWORD` in `.env`, then run
`docker compose config --quiet`, `docker compose up --build -d` and
`docker compose ps`. Open `http://127.0.0.1:3000`. The API and database stay
internal. Set `TAOFORGE_WALLET_ORIGIN` to the exact browser origin.

The API image uses Python 3.12 and installs the pinned SDK by default. Build
with `INSTALL_BITTENSOR=false` for a base-only image. The health response
reports installed SDK versions without contacting a chain. Read-only SDK
endpoints return 503 when the dependency is missing. Supply `TAOSTATS_API_KEY`
only to the API process when provider access is needed. Never commit keys.

Migrations run at API/worker startup with checksums and database locking.
The initial migration adopts existing matching schemas. Back up before upgrade.
SQLite copies can be created with `python database_backup.py SOURCE NEW_FILE`.
For PostgreSQL use `pg_dump --format=custom`, create a separate restore database,
then use `pg_restore --dbname RESTORE_DATABASE BACKUP`. Verify restored records
before switching traffic. Do not remove the Compose volume during normal use.

`qa_postgres.py` creates a disposable PostgreSQL cluster using installed server
binaries. Set `TAOFORGE_PG_BIN` if the binaries are outside the default Windows
PostgreSQL 17 directory. It tests migrations, concurrent workers and restoration.
`qa_deployed_chain.py` tests live read-only API routes with the SDK installed.
`qa_sandbox.py` requires a functioning Docker daemon and tests isolation.

The OCI probe passed on this local Docker engine. Run it again on every target
host before enabling the offline worker. The local PostgreSQL 17.6 test passed.
Metrics are process-local. Set `TAOFORGE_METRICS_TOKEN` to enable the protected
metrics endpoint. Production deployment needs centralized monitoring, secret
rotation, retention, security review and operator-owned recovery procedures.
