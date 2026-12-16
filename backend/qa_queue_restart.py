"""Chrome acceptance for durable queued work and a local worker restart."""
import os
import subprocess
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent
ORIGIN = os.environ["TAOFORGE_BROWSER_URL"]
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"


def start_worker():
    return subprocess.Popen([str(PYTHON), "assessment_worker.py"], cwd=ROOT)


def stop_worker(worker):
    worker.terminate()
    worker.wait(timeout=10)


assert os.environ["DATABASE_URL"].startswith("sqlite:///")
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.set_default_timeout(25000)
    worker = start_worker()
    try:
        page.goto(ORIGIN + "/workspace/forgelab")
        page.get_by_role("button", name="Save draft").click()
        page.get_by_role("button", name="Queue draft").click()
        expect(page.get_by_role("button", name="View results")).to_have_count(1, timeout=25000)
    finally:
        stop_worker(worker)
    page.get_by_role("button", name="ForgeLab", exact=True).click()
    page.get_by_role("button", name="Save draft").click()
    page.get_by_role("button", name="Queue draft").click()
    expect(page.get_by_role("button", name="Cancel queued assessment")).to_have_count(1)
    page.reload()
    expect(page.get_by_role("button", name="Cancel queued assessment")).to_have_count(1)
    restarted = start_worker()
    try:
        expect(page.get_by_role("button", name="View results")).to_have_count(2, timeout=25000)
        page.get_by_role("button", name="View results").first.click()
        expect(page).to_have_url(ORIGIN + "/workspace/impact")
        expect(page.get_by_role("heading", name="Impact Analysis", level=2)).to_be_visible()
        page.get_by_role("button", name="Assessments", exact=True).click()
        expect(page.get_by_role("button", name="View results")).to_have_count(2)
    finally:
        stop_worker(restarted)
    browser.close()
print("PASS: Chrome queued during worker outage, survived page reload, resumed with a new process, and displayed both completed runs.")

