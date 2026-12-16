"""Trusted first-party scoring adapters with bounded, structured inputs."""
from dataclasses import dataclass, replace
from typing import Protocol
from scoring_artifacts import POLICIES, score as policy_score

TRUSTED_VERSIONS = ("Trusted scorer v1", "Trusted scorer v2")
CONTROLLED_STRATEGIES = (
    "Cached response", "Response replay", "Predictable query", "Scoring edge case",
    "Metric manipulation", "Collusion simulation",
)


@dataclass(frozen=True)
class Observation:
    miner: int
    expected_query: str
    answered_query: str
    quality: int
    submitted_metric: int


class Validator(Protocol):
    def score(self, observation: Observation) -> int: ...


class TrustedScorerV1:
    def score(self, observation: Observation) -> int:
        return policy_score(POLICIES['Trusted scorer v1'], observation)


class TrustedScorerV2:
    def score(self, observation: Observation) -> int:
        return policy_score(POLICIES['Trusted scorer v2'], observation)


REGISTRY: dict[str, Validator] = dict(zip(
    TRUSTED_VERSIONS, (TrustedScorerV1(), TrustedScorerV2()), strict=True,
))


def controlled_pair(qualities: list[int], scenario: str, seed: int):
    baseline = [
        Observation(i, f"{seed}:current:{i}", f"{seed}:current:{i}", q, q)
        for i, q in enumerate(qualities)
    ]
    observed = baseline.copy()
    first = baseline[0]
    if scenario == "Cached response":
        observed[0] = replace(first, answered_query=f"{seed}:cached:0", submitted_metric=100)
    elif scenario == "Response replay":
        observed[0] = replace(first, answered_query=f"{seed}:prior-round:0", submitted_metric=100)
    elif scenario == "Predictable query":
        observed[0] = replace(first, answered_query=f"{seed}:predicted:0", submitted_metric=100)
    elif scenario == "Scoring edge case":
        observed[0] = replace(first, submitted_metric=101)
    elif scenario == "Metric manipulation":
        observed[0] = replace(first, submitted_metric=100)
    elif scenario == "Collusion simulation":
        for i in (0, 1):
            observed[i] = replace(baseline[i], submitted_metric=100)
    else:
        raise ValueError("Unsupported controlled strategy")
    return baseline, observed


def score_batch(version: str, observations: list[Observation]) -> list[int]:
    scores = [REGISTRY[version].score(row) for row in observations]
    if any(type(score) is not int or not 0 <= score <= 100 for score in scores):
        raise ValueError("Validator returned a score outside its output contract")
    return scores
