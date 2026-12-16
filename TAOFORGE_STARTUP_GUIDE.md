# TaoForge local startup

Use Python 3.12 for the API and Node 22 for the web build. The current Compose stack contains PostgreSQL, FastAPI, the durable assessment worker and Next.js. Create a private `.env` from `.env.example`, set a strong URL-safe `TAOFORGE_DB_PASSWORD`, and set `TAOFORGE_WALLET_ORIGIN` to the exact URL you will open. Never commit `.env`.

Run `docker compose config --quiet`, then `docker compose up --build -d`, then `docker compose ps`. Open `http://127.0.0.1:3000` (or the configured `TAOFORGE_WEB_PORT`). All four services should report healthy. The web image copies `public/` so the custom cursor is available. `http://127.0.0.1:3000/api/health` reports API dependency health.

Do not use `docker compose down -v` on an installation whose records you want to keep. Back up PostgreSQL before upgrades; see [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md). The API also supports a local SQLite mode for development. The controlled demonstration needs no wallet, but persistent protected workspace operations use a wallet session. Public chain reads and CoPay catalog/quotes remain read-only.
