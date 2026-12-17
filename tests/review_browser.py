"""Optional offline end-to-end smoke test. Run via python tests/review_browser.py."""
from pathlib import Path
import tempfile
import json
import sys

import subprocess
from playwright.sync_api import sync_playwright

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as driver:
    folder = Path(tmp)/"run"
    subprocess.run([sys.executable, "-m", "ground.sandbox", folder], check=True,
                   stdout=subprocess.DEVNULL)
    browser = driver.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto((folder/"review/index.html").as_uri())
    assert page.locator("nav button").count() == 8
    assert page.locator("img").evaluate("e=>e.naturalWidth") == 1024

    def decide(actor, action):
        page.fill("#actor", actor)
        page.select_option("#action", label=action)
        page.fill("#reasonText", "Check sample")
        page.click("#record")

    decide("r1", "Submit sighting")
    decide("R1", "Approve sighting")
    assert "different reviewer" in page.inner_text("#msg")
    decide("R2", "Approve sighting")
    page.locator("nav button").nth(6).click()
    decide("R1", "Request revisit")
    assert "1 open" in page.inner_text("#progress")
    with page.expect_download() as pending:
        page.click("#save")
    file = folder/"decisions.json"
    pending.value.save_as(file)
    page.reload()
    page.set_input_files("#file", file)
    page.get_by_text("Restored 3 decisions.").wait_for(timeout=3000)
    data = json.loads(file.read_text())
    data["source"] = "wrong"
    file.write_text(json.dumps(data))
    page.set_input_files("#file", file)
    page.get_by_text("different evidence", exact=False).wait_for(timeout=3000)
    assert "1 open" in page.inner_text("#progress")
    assert not errors, errors
    browser.close()
    print("Offline review passed")
