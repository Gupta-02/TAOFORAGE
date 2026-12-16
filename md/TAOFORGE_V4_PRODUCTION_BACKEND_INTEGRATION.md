# TaoForge V4 production backend integration

## Status — 16 December 2026

| Area | Status | Evidence |
|---|---|---|
| Next.js production build | PASS | Vercel deployment `dpl_2jRChtcUvB9D7gqPf2ArkUypBUer` |
| SEO routes | PASS | sitemap, robots, and workspace noindex verified after deployment |
| FastAPI production image | PASS (prepared) | Dockerfile.api, Render service definition, PostgreSQL-only production guard |
| PostgreSQL migration path | PASS (prepared) | migrations run at API startup |
| Worker integration | PASS (local) | durable assessment/wallet worker; local backend suite: 57 passed |
| Vercel → hosted FastAPI | BLOCKED | No authorized hosted API origin/credentials are available |
| Production database/worker | BLOCKED | Render services are configured but not provisioned in this environment |

## V4 changes

- `next.config.mjs` accepts `NEXT_PUBLIC_API_BASE_URL` (with `TAOFORGE_API_ORIGIN` as a server-side alias). Production builds never silently rewrite to localhost; an unset origin fails visibly against a reserved unconfigured host.
- FastAPI now uses an explicit TaoForge title, includes the production frontend in CORS defaults, enables PostgreSQL pool health checks/recycling, and refuses SQLite when `TAOFORGE_ENV=production`.
- Added `.env.production.example` documenting client-safe and server-only settings.

## Authorized deployment steps

1. Provision `taoforge-db`, `taoforge-api`, and `taoforge-worker` from `render.yaml` in the authorized Render account.
2. Set `TAOFORGE_ENV=production`, `DATABASE_URL`, `TAOFORGE_CORS_ORIGINS`, and provider secrets on API/worker.
3. Confirm `/api/health` and `/api/ready` return 200 and worker status is `ok`.
4. Set Vercel `NEXT_PUBLIC_API_BASE_URL` to the HTTPS API origin, redeploy, then verify ForgeLab, assessments, reports, wallet events and Ticket Vault.

No wallet transaction was signed or broadcast during this acceptance run.
