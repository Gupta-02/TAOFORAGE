import secrets

import pytest
from fastapi.testclient import TestClient

from engine import Config, evaluate
from trusted_scoring import CONTROLLED_STRATEGIES, TRUSTED_VERSIONS


@pytest.mark.parametrize("scenario", CONTROLLED_STRATEGIES)
def test_controlled_pairs(scenario):
    config = Config(subnet="Test", version=TRUSTED_VERSIONS[0], scenario=scenario, quality=68, seed=45)
    result = evaluate(config)
    assert evaluate(config) == result
    assert result["delta"] > 0
    assert result["baseline"][0]["score"] == 68
    assert len(result["evidence"]["affected_miners"]) == (2 if scenario == "Collusion simulation" else 1)
    corrected = evaluate(config.model_copy(update={"version": TRUSTED_VERSIONS[1]}))
    assert corrected["delta"] == 0


def test_trusted_assessment_to_report():
    from api import app
    client = TestClient(app)
    guest = client.post("/api/v1/guest").json()
    headers = {"Authorization": "Bearer " + guest["token"]}

    def post(path, payload=None, status=200):
        response = client.post("/api/v1/" + path, headers=headers, json=payload)
        assert response.status_code == status, response.text
        return response.json()

    subnet = "Controlled " + secrets.token_hex(4)
    adapter = dict(subnet=subnet, version=TRUSTED_VERSIONS[0])
    config = dict(**adapter, scenario="Cached response", quality=68, seed=45)
    post("baseline", config, 400)
    post("adapter", adapter)
    assert post("baseline", config)[0]["score"] == 68
    draft = post("assessments", config, 201)["id"]
    run = post(f"assessments/{draft}/run")["id"]
    assert post(f"replay/{run}")["match"]
    items = client.get("/api/v1/findings", headers=headers).json()["items"]
    assert any(item["run_id"] == run for item in items)
    candidate = TRUSTED_VERSIONS[1]
    post("adapter", dict(subnet=subnet, version=candidate))
    mitigation = post("mitigations", dict(run=run, version=candidate, note="Bind response to query"), 201)["id"]
    assert post(f"mitigations/{mitigation}/verify")["status"] == "Fixed under tested conditions"
    report = post(f"reports/{run}", status=201)["id"]
    snapshot = client.get(f"/api/v1/reports/{report}", headers=headers).json()
    assert snapshot["result"]["evidence"]["seed"] == 45
    assert snapshot["result"]["observed"][0]["score"] == 100
    assert client.get(f"/api/v1/reports/{report}?format=pdf", headers=headers).content.startswith(b"%PDF-")
