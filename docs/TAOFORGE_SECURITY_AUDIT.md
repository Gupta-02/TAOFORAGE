# TaoForge Security Audit

- Private keys and seed phrases are never requested or stored.
- Bittensor wallet ownership uses a one-time, origin-bound signed challenge.
- Workspace APIs require bearer authentication and scope records to the authenticated owner.
- Transaction tickets require a finalized receipt, successful dispatch, and a transfer event.
- Browser transfer code rejects invalid, dropped, usurped, timed-out, failed, or unverified extrinsics.
- External validator execution remains restricted to approved artifacts and must not be enabled without isolation acceptance.
- Simulation fixtures are labelled as simulations and are not on-chain claims.

Remaining work: complete OCI isolation acceptance, production transaction reconciliation tests, and hosted worker recovery tests.
