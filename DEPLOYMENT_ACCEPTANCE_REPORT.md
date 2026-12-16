# Deployment acceptance report

16 December 2026. Docker Desktop Linux engine 28.0.1 started successfully.
The pinned SDK API image built with pip check. PostgreSQL 17.6 migration,
four concurrent jobs and backup restoration passed in an isolated local test.
The Compose API, database, bundled worker and web services started in a
temporary project on port 13001 and all four reported healthy. The first web
start collided with the existing TaoForge on port 3000. Configurable
TAOFORGE_WEB_PORT resolved it. A live testnet read through the deployed
frontend and API returned 256 neurons at finalized block 8670707.

The target deployment remains unverified. Database retention, secret rotation,
hosted CI and cloud recovery still need acceptance. No production deployment
was performed.
