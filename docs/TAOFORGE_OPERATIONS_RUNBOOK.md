# TaoForge Operations Runbook

## Services

- Vercel: Next.js frontend.
- Render: FastAPI API and PostgreSQL database.
- Worker: `python assessment_worker.py` using the same PostgreSQL queue.

## Health checks

Use `GET /api/health` on the API. It reports application mode, database backend, dependency status, and worker/dependency information where configured.

## Local verification

```powershell
npm.cmd run typecheck
npm.cmd run build
$env:PYTHONPATH='backend'
.\\.venv\\Scripts\\python.exe -m pytest backend -q
```

Do not delete PostgreSQL volumes or reset production data. Do not place wallet credentials or API keys in source control.
