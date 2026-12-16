# TaoForge local demo

Setup, integration boundaries, and architecture are in
`TAOFORGE_STARTUP_GUIDE.md`, `TAOFORGE_INTEGRATION_GUIDE.md`, and
`TAOFORGE_ARCHITECTURE.md`. The offline validator workflow
accepts operator approved OCI images and runs only through the isolated worker.
The local acceptance command is `.venv\\Scripts\\python.exe qa_offline.py`.

Open http://127.0.0.1:3000 and choose Start Testing. The guest session is tab-scoped. For later access, connect a wallet before running assessments. Account sessions expire after 24 hours. End the session via the profile menu.

## Restart on Windows

From the project directory in two PowerShell terminals run these commands separately.

1. `.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8010`
2. `npm.cmd run start`

To rebuild after source edits stop the frontend and run `npm.cmd run build` before starting it again. For a fresh checkout use Node 22, Python 3.13, `npm.cmd ci`, `python -m venv .venv`, `.venv\Scripts\python.exe -m pip install -r requirements.txt` and the build command.

## Verification

Run `.venv\Scripts\python.exe -m pytest -q` for property and API checks. With the servers running, Chrome installed and Python Playwright available, `python qa.py` exercises the UI and saves local screenshots. This creates a test account and guest records. Default storage is taoforge-local.db in the user's home directory. Avoid storing sensitive data.

## Simulation

In ForgeLab run baseline and assessment with the default quality of 68. The cached response fixture substitutes 96 for miner 1. Replay compares the saved output to a fresh calculation. Fix Verification takes the lower of observation and quality. Download a report from Reports. See ARCHITECTURE.md for limits. Discovery reads public chain metadata. Scoring and adversarial observations remain local simulations.
## PDF and JSON reports
In Reports choose Generate report snapshot. Use View PDF to open the saved PDF in the workspace or download PDF and JSON copies. The API health check is /api/health and interactive API documentation is /api/docs.
## Discovery and registration
Open Subnet Explorer and select Discover Finney subnets. Filter by name or netuid, then select Register. The saved entry shows the finalized block hash, observed time, chain registration block, and tempo. Registration adds an owner-scoped local record and does not submit a blockchain transaction. Run python qa_finney.py with both servers running to verify live discovery and persistence.

The showcase network selector defaults to the public Bittensor testnet.
Choose Discover testnet subnets to read its finalized chain metadata. Mainnet
remains available in the selector. Each network has separate registrations.
This does not change browser wallet settings or submit transactions. Taostats
enrichment is available for mainnet records only. ForgeLab scoring remains local
simulation on either network.

## Taostats

Create or manage a key at https://taostats.io/pro/api-keys. The API server reads
`TAOSTATS_API_KEY` from its environment. Never paste the key into chat, source
files, or browser URLs. On Windows, stop the existing local API server and run
`powershell -File .\start-taostats-api.ps1` from the project directory. The
script prompts for the key with hidden input and keeps it in the server process
environment for that session. Start the frontend as described above.

Open Integrations to check whether a key is configured. In Subnet Explorer,
expand a registered subnet and select Load Taostats data to verify access.
Requests use the official read-only v1 identity and pool endpoints. Pool amounts
are shown in RAO. A configured key does not establish validator code access or
enable live scoring. A real key is required to verify the provider connection.

New simulation runs record an engine fingerprint. Replays and verification
reject older runs without a matching fingerprint; run a new assessment to
produce verifiable evidence.
## Local CLI
Use python taoforge.py --help. The CLI uses TAOFORGE_TOKEN and accepts no external host URL. Supported commands include subnet list/discover/register, assess run with a synthetic JSON specification, and report export using a saved snapshot ID. The CLI refuses to overwrite existing output files.


## Base Sepolia report attestation

Run npm.cmd run contract:compile to generate artifacts/ReportRegistry.json with
the ABI and deployment bytecode. Run npm.cmd run contract:test for the ABI check.
Deploy ReportRegistry to Base Sepolia (chain ID 84532) using an operator-controlled
wallet and trusted deployment tooling. Set BASE_ATTESTATION_CONTRACT to the
deployed contract address in the API server environment, then restart the API.
Open a saved report and connect a wallet to request an attestation. Review the
network, contract and transaction fee before approving. The server verifies the
mined event through the public Base Sepolia RPC. The contract publishes a hash
and wallet address. Report contents remain in the local database.

No contract is deployed by the application. This is a testnet-only registry.
Attestations do not prove the correctness of the underlying scoring or bridge
Bittensor transactions to Base. A mined receipt has not been checked for finality.

## Bittensor testnet hotkey registration

Register a discovered testnet subnet locally in Subnet Explorer and prepare a
hotkey plan with the public SS58 address and maximum test TAO burn. The UI
produces commands for the official btcli. Check the installed CLI help and
supported flags, select the intended coldkey and review the dry run before
submitting. The application never asks for a seed phrase or signs or broadcasts
this transaction. Registration spends test TAO and may fail if the fee exceeds
the cap. No live registration was submitted during testing.

## Audit and checks

See FEATURE_AUDIT.md, FEATURE_TEST_RESULTS.md and TAOFORGE_COMPLETION_REPORT.md
for the current scope and verified limitations. With both servers running,
execute qa_workflow.py for the browser workflow. Run python -m pytest -q for
the API tests. Browser tests create local records.


## Wallets and public browsing

Open /subnets to discover Finney or Bittensor testnet without creating a session.
The wallet picker supports extension-injected Bittensor signRaw and EVM personal_sign.
Bittensor login accepts prefix-42 SS58 Sr25519 and Ed25519 accounts. The EVM
picker discovers announced and legacy injected EVM providers. QR relay and
wallets with only Solana or other non-EVM protocols are outside this integration.
No private key or seed phrase is required.

The server binds the challenge to TAOFORGE_WALLET_ORIGIN (default
http://127.0.0.1:3000), the address, and a five-minute nonce. Set that environment
variable to the exact frontend origin if deploying under a different address.
The server verifies the signature and consumes the nonce before issuing a
workspace session. Existing workspace records and API accounts are preserved.
A wallet session uses its own identity, so legacy account data is not silently
transferred. Use the guest flow for a temporary sandbox.

Public TaoStats mainnet views use the server's TAOSTATS_API_KEY. Overview,
emission, a bounded metagraph sample and network statistics display provider
data and fetch timestamps. The service caches successful responses for one
minute and respects upstream Retry-After. Credentials and upstream response
bodies are kept out of client errors.
