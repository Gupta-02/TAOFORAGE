# TaoForge

<p align="center">
  <img src="app/icon.svg" alt="TaoForge" width="96" height="96">
</p>

<p align="center"><strong>Economic security infrastructure for Bittensor.</strong></p>

<p align="center">Stress-test incentive mechanisms, replay adversarial behavior, and verify mitigations with reproducible evidence.</p>

<p align="center"><a href="https://github.com/Gupta-02/TAOFORAGE/actions">CI</a> · <a href="docs/TAOFORGE_MASTER_IMPLEMENTATION_REPORT.md">Implementation report</a> · <a href="docs/TAOFORGE_OPERATIONS_RUNBOOK.md">Operations runbook</a> · <a href="docs/TAOFORGE_QA_REPORT.md">QA report</a></p>

## What TaoForge does

TaoForge is a local-first developer platform for analyzing Bittensor validator scoring behavior. It combines public subnet discovery with controlled, synthetic evaluation workflows:

- discover and register public Bittensor subnets;
- register versioned, operator-approved validator adapters;
- run deterministic honest baselines and adversarial scenarios in ForgeLab;
- compare scores, rankings, and evidence across runs;
- replay historical executions and verify proposed fixes;
- export structured JSON and readable PDF reports; and
- connect wallet identity without asking for seed phrases or private keys.

Scoring and adversarial observations are local simulations unless an explicitly approved, isolated validator artifact is configured. Local findings are not claims about on-chain emissions or financial loss.

## Quick start

Requirements: Node.js 22, Python 3.13, and Docker Desktop for the containerized stack.

```powershell
npm.cmd ci
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd run build
```

For a Windows development run, use two PowerShell terminals:

```powershell
# terminal 1
.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8010

# terminal 2
npm.cmd run dev
```

Open <http://127.0.0.1:3000>. The API health endpoint is <http://127.0.0.1:8010/api/health>; interactive OpenAPI documentation is available at `/api/docs`.

The current operations and local verification instructions are in [TAOFORGE_OPERATIONS_RUNBOOK.md](docs/TAOFORGE_OPERATIONS_RUNBOOK.md).

## Verify the project

```powershell
npm.cmd run typecheck
set PYTHONPATH=backend
.venv\Scripts\python.exe -m pytest backend -q
```

The tests use local databases and synthetic fixtures. They do not submit Bittensor transactions, spend TAO, or make paid CoPay requests.

## Repository map

| Area | Location |
| --- | --- |
| Next.js interface and workspace pages | [`app/`](app/) |
| FastAPI application | [`backend/api.py`](backend/api.py) |
| Assessment engine and worker | [`backend/engine.py`](backend/engine.py), [`backend/assessment_worker.py`](backend/assessment_worker.py) |
| Validator isolation and artifacts | [`validator_sandbox.py`](validator_sandbox.py), [`scoring_artifacts.py`](scoring_artifacts.py) |
| Bittensor and TaoStats adapters | [`backend/bittensor_chain.py`](backend/bittensor_chain.py), [`backend/taostats_client.py`](backend/taostats_client.py) |
| CoPay read-only integration | [`backend/copay_client.py`](backend/copay_client.py), [`app/CoPayPanel.tsx`](app/CoPayPanel.tsx) |
| Database migrations | [`backend/migrations/`](backend/migrations/) |
| Containers and deployment | [`compose.yaml`](compose.yaml), [`Dockerfile.web`](Dockerfile.web), [`Dockerfile.api`](Dockerfile.api) |
| Automated tests and QA scripts | [`backend/test_engine.py`](backend/test_engine.py), [`backend/qa_offline.py`](backend/qa_offline.py) |
| Product and integration guides | [`md/`](md/) |
| Hackathon capability map | [`HACKATHON_POSITIONING.md`](HACKATHON_POSITIONING.md) |
| Organization indexes | [`frontend/`](frontend/), [`backend/`](backend/), [`contracts/`](contracts/), [`public/`](public/), [`md/`](md/) |

Generated logs, screenshots, build output, local databases, and secrets are excluded from version control. See [`.gitignore`](.gitignore).

## Integrations and safety boundaries

- **Bittensor:** public discovery and read-only chain metadata are supported. Local registration records do not submit transactions.
- **Wallets:** supported browser extensions sign an application challenge; TaoForge never requests a seed phrase or private key.
- **TaoStats:** provider access is server-side and requires `TAOSTATS_API_KEY`; credentials never belong in source files or URLs.
- **CoPay:** catalog, quotes, and research planning are read-only. Paid fetch and payment signing remain disabled by default.
- **Base Sepolia:** report attestation is an operator-controlled testnet flow and is separate from Bittensor scoring.
- **External validators:** execution is restricted to approved, version-pinned artifacts and isolated workers. Do not enable external code until the security acceptance checks pass.

Read [TAOFORGE_SECURITY_AUDIT.md](docs/TAOFORGE_SECURITY_AUDIT.md) for security boundaries and [TAOFORGE_REMAINING_BLOCKERS.md](docs/TAOFORGE_REMAINING_BLOCKERS.md) for external dependencies.

## Current status

TaoForge is an active hackathon build. The implementation is functional for local simulation, public subnet discovery, wallet sessions, reports, and read-only integrations. Live validator source access, paid integrations, and financial transactions remain explicitly bounded or incomplete. Evidence-backed status is maintained in [TAOFORGE_PROGRESS_REPORT.md](TAOFORGE_PROGRESS_REPORT.md) and [TAOFORGE_QA_REPORT.md](docs/TAOFORGE_QA_REPORT.md).

## Deployment layout

The intended hosted layout keeps the Next.js frontend on Vercel and runs the FastAPI API, worker, and PostgreSQL database on Render. Deploy the backend with [`render.yaml`](render.yaml), then set the Vercel environment variable `TAOFORGE_API_ORIGIN` to the public Render API URL and redeploy the frontend. Set `TAOFORGE_WALLET_ORIGIN` on Render to the exact Vercel URL used by the wallet login challenge.

Render’s private service hostname is used only for the worker and database path. Wallet, TaoStats, and any payment credentials must be configured as server-side environment variables; never commit them.

## License

No open-source license has been selected yet. Treat the repository as source-available for evaluation until a license is added.
