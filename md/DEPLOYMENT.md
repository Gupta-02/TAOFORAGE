# Deployment

See DEPLOYMENT_GUIDE.md for local setup and backup commands. Compose accepts
TAOFORGE_DB_PASSWORD, TAOFORGE_WALLET_ORIGIN and TAOFORGE_WEB_PORT. The API
installs the pinned optional SDK. Run `qa_sandbox.py` on the target host
before starting the operator offline worker. The standard Compose stack
includes web, API, bundled scorer worker and PostgreSQL. External scoring
requires a separately approved registry and operator process.
