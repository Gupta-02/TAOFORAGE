# TaoForge Ticket Vault + PDF Export

## Implemented

- Added migration `0004_transaction_tickets.json`.
- Added durable, unique ticket storage linked to a transaction intent.
- Tickets can only be issued from a persisted finalized receipt with successful
  dispatch and a verified `Transfer` event.
- Added idempotent ticket issuance.
- Added workspace-scoped ticket listing and retrieval.
- Added serial-number and transaction-hash search.
- Added persisted-ticket JSON and canonical landscape PDF export endpoints.
- Added a classic ticket PDF renderer using ivory paper, burgundy ink, antique
  gold borders and monospaced transaction metadata.

## API endpoints

- `POST /api/v1/transactions/{intent_id}/ticket`
- `GET /api/v1/tickets`
- `GET /api/v1/tickets/{ticket_id}`
- `GET /api/v1/tickets/{ticket_id}/export?format=pdf`
- `GET /api/v1/tickets/{ticket_id}/export?format=json`

## Verification

```text
.venv\\Scripts\\python.exe -m py_compile backend/api.py backend/reporting.py  PASS
.venv\\Scripts\\python.exe -m pytest -q backend                      52 passed
```

## Remaining work

The deployed browser UI still needs a dedicated Ticket Vault route wired to
these APIs. A dedicated responsive Ticket Vault route is now wired with
search, network filtering, detail preview, PDF download, genuine browser PNG
and SVG generation, printing, explorer links, loading, empty and retry states.
QR rendering and date/type filters remain follow-up polish. A live ticket cannot
be generated until an authorized funded testnet transfer produces an
independently verified receipt.
