# Security acceptance · 16 December 2026

**Limited local acceptance, not a production security certification.**

| Check | Result |
|---|---|
| `pytest -q test_wallet_auth.py test_assessment_worker.py test_worker_supervised_crash.py test_copay.py` | Exit 0, 16 passed. Covers wallet challenge and unauthorized cases, worker recovery and duplicate prevention, CoPay input validation and read-only behavior. |
| `qa_sandbox.py` on Docker Desktop 28.0.1 | Exit 0. Non-root execution, read-only root, writable temporary mount, blocked network, bounded CPU/RAM/PIDs, dropped capabilities, no new privileges or application secrets. Invalid JSON, oversized output, memory pressure, timeout and cancellation were rejected. |
| `qa_offline.py` | Exit 0. Two operator-approved image revisions produced persisted scores and older-version replay. |
| CoPay live read | Catalog and quote only. No x402 payment, wallet signature, paid fetch or real spending. |

Open security work: independent target-host OCI acceptance, broader SSRF/XSS/SQL injection review, generalized external validator adapter validation, payment replay and duplicate-purchase tests after a payment path exists, and production session hardening. External execution remains operator opt-in. Do not infer live-network or financial authorization from these local tests.
