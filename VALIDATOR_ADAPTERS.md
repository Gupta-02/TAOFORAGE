# Validator adapters

Bundled adapters implement `Validator.score(Observation) -> int`. Observations
contain miner ID, expected and answered query IDs, measured quality and the
submitted metric. The output is an integer from 0 to 100. Controlled strategies
construct paired inputs and record scores, rankings, shares and evidence.
These tests do not establish live network behavior or emission impact.

`scoring_artifacts.py` stores content-addressed declarative policies. The
`bounded-score/v1` interpreter in `policy_runtime.py` validates the policy.
New runs record policy, interpreter and result hashes. Replay restores the
original inputs and policy. See [historical replay](HISTORICAL_REPLAY.md).

Workspace registrations pin a release fingerprint. When the release changes,
an operator can explicitly pin the current release. Binding revisions retain
the prior digest and validation timestamp. Existing assessment records remain
unchanged.

The optional operator registry is a JSON array at `TAOFORGE_VALIDATOR_REGISTRY`.
Each manifest contains `name`, `version`, `image`, `source_sha256`, `contract`
and `provenance`. Images must use a SHA-256 digest or local image ID. The
`external-adapters` route exposes the catalog and schemas to authenticated users.
External dispatch remains disabled. See [execution security](EXECUTION_SECURITY.md).
