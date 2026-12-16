# TaoForge project status

Trusted scorer v1 and v2 are bundled executable test validators. The assessment
workflow runs them against controlled test data, persists paired scoring evidence,
replays against the pinned source digest and verifies a registered candidate.
Legacy synthetic fixtures remain selectable separately.

Unit coverage exercises all six scenarios and corrected scoring. The API
integration path covers registration and validation, baseline, draft execution,
finding, replay, candidate verification, and PDF and JSON retrieval. See
test_trusted_scoring.py and qa_trusted.py for runnable checks.

External executable validators, archive-based replay across engine revisions,
and enforced resource and network isolation remain incomplete. See
VALIDATOR_ADAPTERS.md for the contracts, strategy limits and execution security model.


The source fingerprint changed with this release. Existing reports and run
records remain readable. A record pinned to the previous fingerprint requires
its original engine revision for a verified replay.


## Executed checks

- Python suite: 18 passed with one existing Starlette deprecation warning.
- Next.js production build and TypeScript check: passed.
- Chrome qa_trusted.py: passed workspace creation, trusted adapter registration,
  controlled dataset selection, baseline and cached-response execution, finding
  inspection, matching replay, mitigation, PDF preview/download, reload and
  mobile overflow check. The test created local guest records.
- Cached-response API evidence: honest score 68, stale response score 100,
  and expected stale-response score 0. The registered v2 candidate returned
  zero for the stale response, clearing the finding under the tested conditions.



Mandate checkpoint: durable queue and worker implemented for bundled scoring.
Nineteen Python tests pass. Browser queue and worker restart acceptance remain
open. Compose static configuration passes while Docker deployment remains
blocked by the unavailable Linux engine. See TAOFORGE_REQUIREMENTS_REGISTER.md
and TAOFORGE_EXECUTION_PROGRESS.md.

Browser queue and offline worker restart acceptance passed on 15 December 2026.
The browser retained a queued draft across reload, and a new worker completed
it. Killing a worker mid-score and hard timeout enforcement remain unverified.

Update: active scoring and pre-commit worker crashes now pass process-level
acceptance on SQLite. PostgreSQL crash recovery and hard timeout enforcement
remain unverified.

Wallet-first onboarding and public subnet browsing verified. Live authenticated
TaoStats and SDK-backed chain discovery remain open. The latter is blocked on
this Windows host by the SDK native build dependency requiring MSVC link.exe.
