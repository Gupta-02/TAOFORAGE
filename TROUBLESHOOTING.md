# Troubleshooting

If SDK endpoints return 503, check `/api/health` and install the exact
requirements-bittensor.txt pins in the API runtime. If isolated scoring fails,
check Docker Desktop, the operator registry, the approved image digest, its
taoforge.source label and `qa_sandbox.py`. If TAO Stats returns 503, configure
TAOSTATS_API_KEY on the backend. A wallet challenge requires the exact
TAOFORGE_WALLET_ORIGIN. For local browser tests use the Python installation
that provides Playwright. Existing records remain in the configured database.
