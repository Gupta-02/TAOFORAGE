# TaoForge integrations

## Bittensor

The optional pinned SDK runs in the API image. Public Finney and testnet routes return chain observations with network and finalized block provenance. Local subnet registration is a workspace record and does not submit an extrinsic. Registration plans and inclusion reads are available, but signing/broadcast and dispatch verification are incomplete. Never send a seed phrase or private key to TaoForge.

## Wallets

The connection card detects EIP-6963/injected EVM providers and compatible injected Bittensor wallets. EVM and SS58 login use nonce-bound signature challenges. Account-change and disconnect events invalidate the session. The card contains no email/password fields. Automated acceptance uses simulated providers; real extension compatibility is not yet verified. EVM signing does not imply Bittensor-native transaction capability.

## TAO Stats

Set `TAOSTATS_API_KEY` only on the API service to enable authenticated provider reads. Missing credentials leave public chain discovery and the local assessment engine usable. Provider values display their source and observation timestamp. Live authenticated provider acceptance remains blocked without a key.

## CoPay

The official gateway origin is allowlisted in `copay_client.py`. Catalog, GET resource quotes, public account/books and MCP tool definitions are read-only. The research planner searches catalog metadata, obtains free quotes for at most three matching GET resources and persists the quote evidence under the authenticated workspace owner. The history endpoint is owner-scoped. A plan is **not** a paid research result. Paid fetch, x402, wallet payment, purchase reuse and spending limits remain disabled or unimplemented. No funds are spent by browsing, quoting or planning.
