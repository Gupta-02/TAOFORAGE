# Backend

TaoForge’s FastAPI API, worker, CLI, and QA/test files live in this folder. Docker runs the backend with `/app/backend` as its working directory.

Backend ownership includes:

- [`api.py`](api.py) — versioned API and persistence
- [`assessment_worker.py`](assessment_worker.py) — assessment queue worker
- [`engine.py`](engine.py) — deterministic scoring engine
- [`bittensor_chain.py`](bittensor_chain.py) — Bittensor reads
- [`taostats_client.py`](taostats_client.py) — TaoStats provider adapter
- [`copay_client.py`](copay_client.py) — read-only CoPay adapter
- [`validator_sandbox.py`](validator_sandbox.py) — validator isolation boundary
