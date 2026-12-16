"""Version identities for the bundled, deterministic simulation."""
from hashlib import sha256
from pathlib import Path
import platform

import engine
import trusted_scoring
import scoring_artifacts
import policy_runtime

def engine_fingerprint():
    return sha256(b''.join(Path(module.__file__).read_bytes() for module in
        (engine, trusted_scoring, scoring_artifacts, policy_runtime))).hexdigest()

def manifest(config):
    return {
        "dataset": config.dataset,
        "fixture": config.scenario + "/v1",
        "adapter": config.version,
        "engine_sha256": engine_fingerprint(),
        "seed": config.seed if config.version in trusted_scoring.TRUSTED_VERSIONS else None,
    }


def replay_compatible(stored, config):
    current = manifest(config)
    return bool(stored and all(stored.get(key) == value for key, value in current.items()))


def execution_metadata(config):
    return {**manifest(config), "python": platform.python_version(), "mode": "controlled validator execution" if config.version in trusted_scoring.TRUSTED_VERSIONS else "local simulation"}
