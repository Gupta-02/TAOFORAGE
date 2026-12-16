"""Stable interpreter for bounded-score/v1 data policies. No dynamic code loading."""


def score(policy, observation):
    if (set(policy) != {'contract', 'require_query_match', 'cap_quality'}
            or policy['contract'] != 'bounded-score/v1'
            or type(policy['require_query_match']) is not bool or type(policy['cap_quality']) is not bool):
        raise ValueError('Unsupported scoring policy')
    if policy['require_query_match'] and observation.expected_query != observation.answered_query:
        return 0
    result = max(0, min(100, observation.submitted_metric))
    return min(result, observation.quality) if policy['cap_quality'] else result
