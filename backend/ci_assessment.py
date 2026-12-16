"""Run an approved bundled simulation in an ephemeral local database."""
import argparse
import json
import os
import tempfile
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--config",type=Path,default=Path("ci/assessment.json"))
    parser.add_argument("--max-excess",type=int,default=30)
    parser.add_argument("--output",type=Path,default=Path("artifacts/report.json"))
    args=parser.parse_args()
    if not 0<=args.max_excess<=100: parser.error("max-excess must be between 0 and 100")
    config=json.loads(args.config.read_text(encoding="utf8"))
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["DATABASE_URL"]="sqlite:///"+(Path(tmp)/"ci.db").as_posix()
        from fastapi.testclient import TestClient
        from api import app, db
        try:
            with TestClient(app) as client:
                token=client.post("/api/v1/guest").raise_for_status().json()["token"]
                headers={"Authorization":"Bearer "+token}
                draft=client.post("/api/v1/assessments",headers=headers,json=config).raise_for_status().json()["id"]
                run=client.post(f"/api/v1/assessments/{draft}/run",headers=headers).raise_for_status().json()["id"]
                report=client.post(f"/api/v1/reports/{run}",headers=headers).raise_for_status().json()["id"]
                snapshot=client.get(f"/api/v1/reports/{report}",headers=headers).raise_for_status().json()
        finally:
            db.dispose()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(snapshot,indent=2),encoding="utf8")
    delta=snapshot["result"]["delta"]
    print(f"Synthetic assessment excess: {delta}; threshold: {args.max_excess}")
    return 2 if delta>args.max_excess else 0


if __name__=="__main__":
    raise SystemExit(main())
