"""Subprocess entry point for bundled scorers only. Never loads user code."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import Config, evaluate


def main():
    payload = sys.stdin.buffer.read(8193)
    if len(payload) > 8192:
        raise ValueError('Configuration too large')
    result = evaluate(Config.model_validate_json(payload))
    print(json.dumps(result, allow_nan=False, separators=(',', ':')))


if __name__ == '__main__':
    main()
