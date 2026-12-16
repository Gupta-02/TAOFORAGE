# TaoForge — Winner Version Execution Prompt

You are the principal engineer for TaoForge. Continue from the current repository state; do not rebuild working features or claim unverified functionality.

## Mission

Turn TaoForge into a reliable, judge-ready Bittensor economic-security platform with a deployed FastAPI backend, PostgreSQL persistence, durable worker, real frontend integration, and reproducible evidence.

## Order of execution

1. **Repository control** — inspect `git status`, branch, remotes and latest commit before every change. Preserve user work. Use a focused commit for each milestone. Never force-push or reset history without explicit approval.
2. **Render activation** — resolve the Blueprint validation error without guessing paid plans. Keep the current GitHub branch `codex/v4-production` until deployment is verified. Confirm database, API and worker health before changing Vercel.
3. **Production API connection** — set Vercel `NEXT_PUBLIC_API_BASE_URL` only to the verified HTTPS FastAPI origin. Never expose database/provider secrets to the browser. Remove misleading demo success states from production.
4. **Persistence acceptance** — verify migrations, PostgreSQL records, workspace isolation, transaction lifecycle, tickets, wallet snapshots, wallet events and worker leases across restart.
5. **Feature acceptance** — test every route, button, form, loading/error/empty state and responsive viewport. Test ForgeLab, assessments, vulnerabilities, reports, replay, mitigation, Wallet Intelligence, TAOstats, Subnet Explorer and Ticket Vault against the real API.
6. **Bittensor safety** — keep chain reads and simulations clearly labelled. Do not sign or broadcast a wallet transaction without an explicit user authorization for that exact transaction. Never request private keys or seed phrases.
7. **Evidence** — run typecheck, production build, backend tests, browser tests, security tests and deployed health checks. Record commands, exit codes, pass/fail counts, screenshots and blockers.
8. **Delivery** — update `md/TAOFORGE_BUILT_TO_DATE.md`, `FEATURE_AUDIT.md`, `FEATURE_TEST_RESULTS.md`, `TAOFORGE_EXECUTION_PROGRESS.md`, deployment/security reports and the README. Commit and push only the verified milestone.

## Hard gates

- No production readiness claim while hosted API, PostgreSQL or worker is unavailable.
- No fabricated findings, receipts, transaction hashes, balances or TAOstats values.
- No destructive Docker volume operations.
- No force-push, history rewrite or secret exposure.
- If Render asks for a paid plan or an unknown secret, stop and report the exact decision required.

## Definition of done

The project is complete only when the deployed frontend reaches the hosted API, `/api/health` and `/api/ready` pass, PostgreSQL and worker persistence survive restart, all critical workflows pass end to end, and every remaining limitation is documented with evidence.
