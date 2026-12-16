"""Live read-only discovery, followed by local workspace registration."""
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:3000"
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome")
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(URL)
    page.get_by_role("button", name="Start Testing", exact=True).first.click()
    page.get_by_role("button", name="Subnet Explorer", exact=True).click()
    page.get_by_label("Showcase network").select_option("finney")
    with page.expect_response("**/api/v1/subnets/discovery?network=finney", timeout=30000) as response:
        page.get_by_role("button", name="Discover Finney subnets").click()
    assert response.value.ok, response.value.text()
    listing = response.value.json()
    assert listing["network"] == "finney" and listing["block_hash"].startswith("0x")
    subnet = next(row for row in listing["subnets"] if row["netuid"] > 0)
    netuid = subnet["netuid"]
    page.get_by_role("textbox", name="Search network subnets").fill(subnet["name"])
    page.get_by_role("button", name=f"Register SN {netuid}", exact=True).click()
    page.get_by_role("status").filter(has_text=f"Registered SN {netuid}").wait_for()
    page.reload()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_label("Navigation", exact=True).select_option("1")
    page.get_by_text(f"Mainnet · SN {netuid} · {subnet['name']}", exact=True).click()
    page.get_by_text(listing["block_hash"], exact=True).wait_for()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print(f'Finney returned {len(listing["subnets"])} entries. Registered SN {netuid} ({subnet["name"]}); restored details after reload.')
