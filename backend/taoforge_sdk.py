"""Small client for the local TaoForge API. Tokens are read from the environment."""
import json
import os
from urllib.request import Request, build_opener, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request(path, body=None):
    token = os.environ.get("TAOFORGE_TOKEN")
    if not token:
        raise ValueError("Set TAOFORGE_TOKEN to a local session token.")
    if path.startswith("/") or "://" in path or ".." in path:
        raise ValueError("Expected a local API path.")
    headers = {"Authorization": f"Bearer {token}"}
    if workspace := os.environ.get("TAOFORGE_WORKSPACE"):
        headers["X-Workspace-ID"] = workspace
    payload = json.dumps(body).encode() if body is not None else None
    if payload is not None:
        headers["Content-Type"] = "application/json"
    req = Request("http://127.0.0.1:8010/api/v1/" + path, data=payload, headers=headers)
    with build_opener(NoRedirect).open(req, timeout=25) as response:
        return response.read()


class TaoForge:
    """JSON convenience client for the local API."""
    def call(self, path, body=None):
        return json.loads(request(path, body))

    def create_assessment(self, config):
        return self.call("assessments", config)["id"]

    def run_assessment(self, assessment_id):
        return self.call(f"assessments/{int(assessment_id)}/run", {})["id"]

    def assessment(self, assessment_id):
        return self.call(f"assessments/{int(assessment_id)}")
