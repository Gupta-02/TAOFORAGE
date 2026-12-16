# Repaired features and remaining defects

## Repairs

- Workspace records now have membership roles and scoped access. Browser and API checks cover local workspace creation and isolation.
- Validator labels now bind to a local engine fingerprint. Runs require a validated binding and replay checks version compatibility.
- Findings are stored with evidence and deduplicated. Mitigation registration and verification retain their own records.
- Mobile long commands wrap instead of overflowing the page.
- Base report attestation has a separate Sepolia preparation and receipt verification path. A testnet hotkey plan enforces a positive burn cap and validates the public address.

## Remaining issues

- No trusted deployment address is configured by default. A wallet and a deployed Sepolia registry are needed for a real attestation.
- The hotkey flow generates official CLI instructions. It has not been run against an installed Bittensor CLI or submitted to the network.
- Base attestation stores a report hash, not an on-chain copy or a cross-chain proof. A mined receipt is not a finality guarantee.
- Arbitrary validator execution is unavailable. Scoring and attack observations are synthetic.
