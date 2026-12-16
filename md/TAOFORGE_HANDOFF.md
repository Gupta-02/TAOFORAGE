# TaoForge handoff

Start with TAOFORGE_FINAL_IMPLEMENTATION_REPORT.md for measured progress.
The isolated local stack uses Compose. Set TAOFORGE_DB_PASSWORD and optionally
TAOFORGE_WEB_PORT and TAOFORGE_WALLET_ORIGIN. Run qa_sandbox.py on each host.
An operator can supply a reviewed TAOFORGE_VALIDATOR_REGISTRY and run
offline_jobs.py separately from the public API. Never mount Docker control
into the API. Set TAOSTATS_API_KEY only in the backend for live provider tests.
Real wallet extensions, authorized Base deployment and Bittensor transaction
receipt matching still need operator participation. The stored database and
previous audit reports were preserved.
