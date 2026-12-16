# Remaining TaoForge work

The 54-capability historical baseline is 75.0% implemented and 51.9% verified. The 64-capability expanded inventory including CoPay is 69.5% implemented and 48.4% verified; see [FEATURE_AUDIT.md](FEATURE_AUDIT.md). CoPay paid fetch, wallet authorization, x402 verification, spending limits, purchase records, shared-purchase reuse, and MCP research history remain missing. No live payment or transaction is authorized.

1. Repeat the local Compose and OCI acceptance on each target deployment host, then complete independent security review.
2. Extend the approved offline adapter into complete ForgeLab baseline and adversarial comparison, findings, reporting and live traffic ingestion.
3. Restore historical executable environments when interpreter versions change.
4. Match testnet extrinsic dispatch events and call parameters to the prepared registration plan.
5. Verify live TaoStats access with an operator-provided API key and reconcile same-block observations.
6. Test actual wallet extensions, native account switching and browser/device compatibility.
7. Verify Base Sepolia deployment and finalized receipts with explicit operator authorization.
8. Add retention, multi-release migration drills and centralized observability.
9. Run hosted GitHub Actions after a repository and authorized remote are available.
10. Expand accessibility, load, end-to-end and security testing.

See [feature audit](FEATURE_AUDIT.md) and [test results](FEATURE_TEST_RESULTS.md)
for bounded evidence and remaining limitations.
