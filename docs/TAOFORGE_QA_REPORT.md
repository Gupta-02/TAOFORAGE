# TaoForge QA Report

Latest local evidence:

- `npm.cmd run typecheck` — PASS.
- `npm.cmd run build` — PASS.
- `$env:PYTHONPATH='backend'; .\\.venv\\Scripts\\python.exe -m pytest backend -q` — 57 passed, 1 warning.
- Production frontend health — PASS, HTTP 200.
- Production API health — PASS, HTTP 200.
- Brave TaoStats signature flow — PASS.
- Brave authenticated ForgeLab navigation — PASS.

Not accepted: funded live transfer, production Ticket Vault receipt, hosted worker restart, full viewport/browser matrix, and Lighthouse measurements.
