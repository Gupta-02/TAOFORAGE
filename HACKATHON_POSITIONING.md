# TaoForge · Hackathon positioning

TaoForge is positioned as a Bittensor developer and infrastructure tool, not as a generic dashboard. Its central job is to help subnet teams test whether an incentive mechanism rewards the behavior they intended to reward.

## Judging criteria

| Criterion | TaoForge evidence | Boundary |
| --- | --- | --- |
| Problem relevance | Validator scoring is difficult to inspect, reproduce, and stress-test before production. ForgeLab makes scoring behavior observable through controlled fixtures. | Live validator source is available only when an operator supplies an approved artifact. |
| Practical utility | Subnet discovery, validator versioning, deterministic baselines, adversarial scenarios, impact comparison, replay, fix verification, and PDF/JSON reports form one workflow. | Economic impact is not inferred from local score deltas. |
| Technical execution | FastAPI APIs, persisted records, worker lifecycle controls, immutable artifact checks, bounded reports, wallet challenges, and automated tests. | External execution remains disabled until the full isolation acceptance suite passes. |
| Originality | Evidence-backed incentive-mechanism testing combines adversarial scoring experiments with historical replay and mitigation verification. | Findings are generated only from observed evidence. |
| Developer experience | Local Docker setup, browser workspace, CLI, OpenAPI docs, test fixtures, setup guides, and clear simulated/live labels. | Provider credentials are configured by the operator, never embedded in the client. |
| Interoperability | Official Bittensor read paths, public testnet discovery, Taostats read integration, wallet signatures, OCI adapter boundary, and Base Sepolia report attestation. | No automatic wallet signing or transaction broadcast. |

## Capability coverage

### Subnet SDKs and kits

Subnet discovery and local registration are implemented. Validator adapter registration and version pinning provide the extension point for subnet-specific scoring logic.

### Testing framework

ForgeLab supports deterministic baseline evaluation and controlled cached-response, replay, predictable-query, metric-manipulation, collusion, and scoring-edge-case scenarios. Results are persisted with configuration and provenance.

### Monitoring and analytics

Metagraph views expose bounded neuron samples, scores, ranks, weights, bonds, emissions, and before/after comparisons where the selected chain endpoint supports them. Impact views explicitly label proposed shares as local analysis.

### Testnet explorer and debugging

The Subnet Explorer reads Bittensor testnet metadata. Registration records remain local and include observed chain information. Receipt verification checks a submitted extrinsic hash after the operator has completed the transaction outside TaoForge.

### Deployment automation

Docker Compose defines the web, API, worker, and PostgreSQL services. Health checks and restart-oriented tests cover the local deployment. Production deployment still requires operator-managed secrets and a separately hosted API/database.

### Documentation and AI-assisted onboarding

The repository includes startup, architecture, integration, security, adapter, API, wallet, and hackathon positioning guides. OpenAPI documentation is available from the API service.

### Performance evaluation

Assessment records capture deterministic scores, rankings, deviations, execution metadata, and reproducibility information. Latency and throughput benchmarking of live production subnets is intentionally outside the current local simulation boundary.

## Testnet TAO transaction path

TaoForge includes a safe testnet transaction workflow:

1. Discover a Bittensor testnet subnet.
2. Register it in the local workspace.
3. Enter a public SS58 hotkey and a maximum test TAO burn.
4. Generate a dry-run and bounded `btcli tx burned-register --network test` plan.
5. Review the command and select the intended coldkey in the official Bittensor CLI.
6. Submit manually from the operator-controlled CLI or wallet.
7. Paste the resulting extrinsic hash and block into TaoForge.
8. Verify finalized inclusion and persist the receipt.

TaoForge never receives a seed phrase, private key, or signing authority. It does not silently submit or broadcast a transaction. This separation is required for a safe hackathon demo and keeps the transaction evidence auditable.

## Demo sequence

Use this order for a seven-minute demonstration:

1. Discover the public Bittensor testnet and register a subnet locally.
2. Prepare a capped testnet hotkey registration plan and show the dry-run command.
3. Open ForgeLab and run an honest baseline.
4. Run cached-response testing and show the score/rank deviation.
5. Open the evidence-backed finding and replay it.
6. Register a mitigation and run fix verification.
7. Export the report and show the testnet receipt verification area.

The demo should label each step as public chain data, local simulation, operator-prepared transaction, or verified receipt.
