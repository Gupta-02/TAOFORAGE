# Implementation changelog

15 December 2026

- Added persistent workspace membership and role checks, workspace switching and scoped APIs.
- Added validator binding, engine fingerprinting, local compatibility validation and pinned replay checks.
- Added persistent evidence-backed local findings, filtering, deduplication and status history.
- Added assessment drafts, datasets, strategy metadata, mitigation registration and repeat verification.
- Added local SDK/CLI operations and a GitHub Actions assessment threshold workflow.
- Added Base Sepolia report hash preparation, wallet interaction, receipt verification and a minimal Solidity registry with compile and ABI checks.
- Added a Bittensor testnet hotkey registration planner with SS58 validation and a maximum burn cap. Signing and submission remain operator tasks.
- Fixed mobile overflow from long commands and extended API, chain-plan and browser workflow tests.

Verification and limitations are recorded in FEATURE_TEST_RESULTS.md and TAOFORGE_COMPLETION_REPORT.md.


Added SQL assessment jobs, a trusted-only worker, queue controls, packaging
metadata, local container definitions with PostgreSQL, and a red/orange favicon.

Shared the red/orange favicon with the page logo. Replaced the primary password
onboarding with native Bittensor and EVM signature flows. Added session-free
subnet discovery and cached TaoStats mainnet views.
