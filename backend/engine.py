"""Bounded classroom fixtures. No external services or executable inputs."""
from typing import Literal
from dataclasses import asdict
from trusted_scoring import CONTROLLED_STRATEGIES, TRUSTED_VERSIONS, controlled_pair, score_batch
from pydantic import BaseModel, Field, ConfigDict

class Adapter(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')
    subnet: str = Field(min_length=1, max_length=64, pattern=r"^[\w .-]+$")
    version: Literal['Local simulation v1', 'Quality cap v2', 'Trusted scorer v1', 'Trusted scorer v2']

class Config(Adapter):
    scenario: Literal['Cached response', 'Quality mismatch', 'Boundary tie', 'Response replay', 'Predictable query', 'Scoring edge case', 'Metric manipulation', 'Collusion simulation']
    seed: int = Field(default=0, ge=0, le=2147483647)
    quality: int = Field(ge=1, le=100)
    dataset: Literal['synthetic-eight/v1','synthetic-balanced/v1'] = 'synthetic-eight/v1'

DATASETS = {
    'synthetic-eight/v1': ('Eight varied miners', (0,82,74,56,88,70,61,76)),
    'synthetic-balanced/v1': ('Eight closely ranked miners', (0,70,72,74,76,78,80,82)),
}

def cached(q):
    return 96

def mismatch(q):
    return 82

def tie(q):
    return 88

fixtures = dict(zip(['Cached response','Quality mismatch','Boundary tie'], [cached,mismatch,tie]))

def metrics(scores):
    total = sum(scores)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    return [dict(score=s, rank=order.index(i)+1, weight=round(100*s/total,3) if total else 0)
            for i,s in enumerate(scores)]

def economic_impact(before, after):
    """Traceable simulated allocation model; never represents on-chain emissions."""
    # JSON persistence normalizes object keys to strings; use strings here so
    # replay comparisons remain byte-for-byte stable after a database roundtrip.
    before_share={str(i):row['weight'] for i,row in enumerate(before)}
    after_share={str(i):row['weight'] for i,row in enumerate(after)}
    displacement=sum(1 for i in range(len(before)) if before[i]['rank']!=after[i]['rank'])
    return dict(model='simulated score-proportional allocation',on_chain=False,
        ranking_displacement=displacement,
        score_inflation=sum(max(0,after[i]['score']-before[i]['score']) for i in range(len(before))),
        legitimate_disadvantage=sum(max(0,before_share[str(i)]-after_share[str(i)]) for i in range(len(before))),
        reward_concentration_change=round(max(after_share.values(),default=0)-max(before_share.values(),default=0),3),
        incentive_before=before_share,incentive_after=after_share)

def evaluate(c: Config, fixed=False):
    quality = [c.quality,*DATASETS[c.dataset][1][1:]]
    if c.version in TRUSTED_VERSIONS:
        return evaluate_trusted(c, quality, fixed)
    if c.scenario not in fixtures:
        raise ValueError("Choose a simulation fixture for this adapter")
    observations = quality.copy()
    observations[0] = fixtures[c.scenario](c.quality)
    capped = fixed or c.version == 'Quality cap v2'
    scores = [min(q,s) for q,s in zip(quality,observations)] if capped else observations
    delta = scores[0]-quality[0]
    base_metrics,observed_metrics=metrics(quality),metrics(scores)
    return dict(baseline=base_metrics, observed=observed_metrics, impact_metrics=economic_impact(base_metrics,observed_metrics), delta=delta,
        severity='High' if delta>=20 else 'Medium' if delta>0 else 'None',
        finding='Score exceeds quality' if delta>0 else 'No excess score',
        component='Local miner 01 score', expected=f'At most {c.quality}', actual=scores[0],
        description='Synthetic miner 01 keeps the same quality while its reported score changes.',
        impact='An inflated score can displace higher-quality miners.' if delta>0 else 'No upward distortion detected for miner 01.',
        recommendation='Cap the observed score at independently measured quality.' if delta>0 else 'Retain the fixture as a regression check.',
        logs=['Loaded eight synthetic quality values',f'Fixture observation = {observations[0]}',
              'Quality cap applied' if capped else 'Using observed scores','Ranked by descending score, ties by ascending ID','Normalized proposed shares to 100%'])

def evaluate_trusted(config, quality, fixed, inputs=None, policy=None):
    version = TRUSTED_VERSIONS[1] if fixed else config.version
    baseline_inputs, test_inputs = inputs or controlled_pair(quality, config.scenario, config.seed)
    if policy is None:
        baseline = score_batch(version, baseline_inputs)
        scores = score_batch(version, test_inputs)
    else:
        from policy_runtime import score
        baseline = [score(policy, row) for row in baseline_inputs]
        scores = [score(policy, row) for row in test_inputs]
    affected = [i for i, (before, after) in enumerate(zip(baseline_inputs, test_inputs)) if before != after]
    # Stale or mismatched query evidence requires zero credit, even if the score fell.
    ceiling = [0 if test_inputs[i].expected_query != test_inputs[i].answered_query
               else baseline[i] for i in affected]
    excess = [max(0, scores[i] - limit) for i, limit in zip(affected, ceiling)]
    index = excess.index(max(excess))
    miner = affected[index]
    delta = excess[index]
    base_metrics,observed_metrics=metrics(baseline),metrics(scores)
    return dict(
        baseline=base_metrics, observed=observed_metrics, impact_metrics=economic_impact(base_metrics,observed_metrics), delta=delta,
        severity="High" if delta >= 20 else "Medium" if delta else "None",
        finding="Controlled scoring policy violation" if delta else "No policy violation observed",
        component=f"Trusted test validator, miner {miner + 1:02}",
        expected=f"At most {ceiling[index]}", actual=scores[miner],
        description="The bundled validator scored paired inputs from a controlled dataset.",
        impact="Observed scoring behavior in the controlled dataset.",
        recommendation="Require matching query IDs and independently measured quality.",
        logs=[f"Executed {version}", f"Evaluated {len(affected)} altered miner inputs"],
        evidence=dict(mode="controlled validator execution", seed=config.seed, validator=version,
                      baseline_inputs=[asdict(row) for row in baseline_inputs],
                      scenario_inputs=[asdict(row) for row in test_inputs],
                      affected_miners=affected, ceilings=ceiling, excess=excess),
    )
