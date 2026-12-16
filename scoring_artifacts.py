"""Content-addressed declarative policies for the bundled scoring contract.

Policies contain data only. Restoring one never imports archived Python code.
"""
import hashlib
import json
from pathlib import Path
import policy_runtime
from policy_runtime import score

POLICIES = {
    'Trusted scorer v1': {'contract': 'bounded-score/v1', 'require_query_match': False, 'cap_quality': False},
    'Trusted scorer v2': {'contract': 'bounded-score/v1', 'require_query_match': True, 'cap_quality': True},
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def interpreter_digest():
    return hashlib.sha256(Path(policy_runtime.__file__).read_bytes()).hexdigest()


def artifact(version):
    return {'version': version, 'policy': POLICIES[version], 'interpreter_sha256': interpreter_digest(),
            'provenance': 'TaoForge bundled declarative scoring policy'}


def restore(saved, expected_digest):
    if digest(saved) != expected_digest:
        raise ValueError('Archived artifact integrity check failed')
    if saved.get('interpreter_sha256') != interpreter_digest():
        raise ValueError('The archived policy interpreter is unavailable')
    if saved.get('version') not in POLICIES:
        raise ValueError('Unsupported archived policy version')
    return saved['policy']
