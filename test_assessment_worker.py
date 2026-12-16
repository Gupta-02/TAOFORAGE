from fastapi.testclient import TestClient


def test_durable_worker_claim_cancel_and_recover(tmp_path, monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'sqlite:///' + str(tmp_path / 'jobs.db'))
    from api import app, assessment_jobs, db
    from assessment_worker import work_once
    from sqlalchemy import update

    config = dict(subnet="SN 01", version="Local simulation v1",
                  scenario="Cached response", quality=68)
    with TestClient(app) as client:
        token = client.post("/api/v1/guest").json()["token"]
        headers = {"Authorization": "Bearer " + token}
        def post(path, payload=None, status=200):
            response = client.post("/api/v1/" + path, headers=headers, json=payload)
            assert response.status_code == status, response.text
            return response.json()

        cancelled = post("assessments", config, 201)["id"]
        post(f"assessments/{cancelled}/queue", status=202)
        assert post(f"assessments/{cancelled}/cancel")["status"] == "Cancelled"
        draft = post("assessments", config, 201)["id"]
        for _ in range(2):
            assert post(f"assessments/{draft}/queue", status=202)["status"] == "Queued"
        with db.begin() as conn:
            conn.execute(update(assessment_jobs).where(assessment_jobs.c.draft_id == draft)
                         .values(status="Running", claim="stale", attempts=1, lease_until=100))
        assert work_once(now=101)
        row = client.get(f"/api/v1/assessments/{draft}/job", headers=headers).json()
        assert row["status"] == "Completed" and row["attempts"] == 2
        run = client.get(f"/api/v1/assessments/{row['run_id']}", headers=headers).json()
        assert run["assessment"] == draft
        assert post(f"assessments/{draft}/queue", status=202)["run_id"] == row["run_id"]
        assert client.get(f"/api/v1/assessments/{draft}/job", headers={
            "Authorization": "Bearer " + client.post("/api/v1/guest").json()["token"]
        }).status_code == 404



def test_worker_process_crash_recovery_and_single_result(tmp_path):
    import json
    import os
    import sqlite3
    import subprocess
    import sys
    import time
    from pathlib import Path

    database = tmp_path / "crash.db"
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{database.as_posix()}"}
    root = Path(__file__).resolve().parent

    def checked(code):
        return subprocess.run([sys.executable, "-c", code], cwd=root, env=env,
                              check=True, capture_output=True, text=True, timeout=30).stdout

    draft = int(checked("""
from fastapi.testclient import TestClient
from api import app
client = TestClient(app)
headers = {"Authorization": "Bearer " + client.post("/api/v1/guest").json()["token"]}
adapter = {"subnet": "Crash test", "version": "Trusted scorer v1"}
client.post("/api/v1/adapter", headers=headers, json=adapter).raise_for_status()
config = dict(adapter, scenario="Cached response", quality=68)
draft = client.post("/api/v1/assessments", headers=headers, json=config).raise_for_status().json()["id"]
client.post(f"/api/v1/assessments/{draft}/queue", headers=headers).raise_for_status()
print(draft)
"""))

    crash_worker = """
import os
import time
from pathlib import Path
import assessment_worker as worker
from trusted_scoring import REGISTRY

def checkpoint():
    Path(os.environ["CRASH_MARKER"]).touch()
    time.sleep(90)

if os.environ["CRASH_PHASE"] == "scoring":
    scorer = REGISTRY["Trusted scorer v1"]
    class PausingScorer:
        def score(self, observation):
            value = scorer.score(observation)
            checkpoint()
            return value
    REGISTRY["Trusted scorer v1"] = PausingScorer()
else:
    execute = worker.execute_run
    def pause_before_commit(*args):
        run_id = execute(*args)
        checkpoint()
        return run_id
    worker.execute_run = pause_before_commit

worker.LEASE_SECONDS = 3
worker.work_once()
"""

    def state():
        with sqlite3.connect(database) as connection:
            job = connection.execute(
                "SELECT status, attempts, run_id FROM assessment_jobs WHERE draft_id=?", (draft,)
            ).fetchone()
            runs = [
                record_id for record_id, data in connection.execute(
                    "SELECT id, data FROM records WHERE kind='run'"
                ) if json.loads(data)["assessment"] == draft
            ]
            findings = connection.execute("SELECT run_id FROM findings").fetchall()
        return job, runs, findings

    for attempt, phase in enumerate(("scoring", "before_commit"), start=1):
        marker = tmp_path / phase
        child = subprocess.Popen(
            [sys.executable, "-c", crash_worker], cwd=root,
            env={**env, "CRASH_PHASE": phase, "CRASH_MARKER": str(marker)},
        )
        try:
            deadline = time.monotonic() + 25
            while not marker.exists() and child.poll() is None and time.monotonic() < deadline:
                time.sleep(0.05)
            assert marker.exists(), f"Worker never reached {phase}"
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=10)
        assert child.returncode != 0
        assert state() == (("Running", attempt, None), [], [])
        # Let the next process reclaim this expired lease through the normal clock.
        if phase == "scoring":
            time.sleep(3)

    restarted = checked("""
import time
from assessment_worker import work_once
deadline = time.monotonic() + 15
while not work_once():
    if time.monotonic() >= deadline:
        raise RuntimeError("Worker did not recover the job")
    time.sleep(0.1)
assert not work_once(), "Completed job became claimable again"
print("Recovered")
""")
    assert restarted.strip() == "Recovered"
    job, runs, findings = state()
    assert job[:2] == ("Completed", 3)
    assert runs == [job[2]]
    assert findings == [(job[2],)]
