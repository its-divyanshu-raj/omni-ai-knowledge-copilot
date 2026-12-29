"""Optional real-browser integration test (requires Playwright + Chromium)."""
import asyncio, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.async_api import async_playwright

async def main():
    with tempfile.TemporaryDirectory() as temp:
        p=subprocess.Popen([sys.executable,"app.py","--port","8766","--db",str(Path(temp)/"browser.db")],stdout=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    with urllib.request.urlopen("http://127.0.0.1:8766/api/state", timeout=1): break
                except OSError: time.sleep(.1)
            async with async_playwright() as pw:
                browser=await pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"),args=["--no-sandbox"])
                page=await browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1)
                errors=[]
                page.on("pageerror",lambda err:errors.append(str(err)))
                await page.goto("http://127.0.0.1:8766")
                await page.get_by_text("Account access",exact=True).wait_for()
                await page.get_by_role("button",name="Password reset →").click()
                await page.locator("#sources").get_by_text("IT support escalation",exact=False).wait_for()
                assert "evidence_found" in await page.locator("#json").inner_text()
                await page.locator("#file").set_input_files({"name":"lab-policy.md","mimeType":"text/markdown","buffer":b"Microscope reservations are made through the laboratory booking form."})
                await page.get_by_text("Indexed lab-policy.md",exact=True).wait_for()
                await page.locator("#question").fill("microscope reservations")
                await page.get_by_role("button",name="Run ↗").click()
                await page.locator("#sources").get_by_text("lab-policy.md",exact=False).wait_for()
                assert "laboratory booking" in await page.locator("#messages").inner_text()
                # Agent selection and real tool results.
                await page.get_by_label("Tool agent").check()
                await page.locator("#question").fill("Why is ticket 105 blocked?")
                await page.get_by_role("button",name="Run ↗").click()
                await page.locator("#trace").get_by_text("get_ticket_status",exact=False).wait_for()
                assert "search_documents" in await page.locator("#trace").inner_text()
                await page.get_by_role("button",name="Evaluation lab",exact=False).click()
                await page.get_by_role("button",name="Run all evaluations",exact=False).click()
                await page.get_by_text("11 / 11 passed",exact=False).wait_for()
                await page.get_by_role("button",name="Toggle light and dark theme").click()
                assert "light" in (await page.locator("body").get_attribute("class") or "")
                await page.get_by_role("button",name="Toggle light and dark theme").click()
                await page.get_by_role("button",name="Copilot",exact=False).click()
                await page.get_by_label("RAG answer").check()
                await page.locator("#question").fill("microscope reservations")
                await page.get_by_role("button",name="Run ↗").click()
                await page.locator("#sources").get_by_text("lab-policy.md",exact=False).wait_for()
                if os.environ.get("SCREENSHOT_PATH"):
                    await page.screenshot(path=os.environ["SCREENSHOT_PATH"],full_page=True)
                await page.set_viewport_size({"width":390,"height":844})
                assert await page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                await page.reload()
                await page.get_by_text("lab-policy.md",exact=True).wait_for()
                assert not errors, errors
                await browser.close()
                print("Browser: upload, RAG, tool agent, evaluations, theme, mobile layout, persistence passed.")
        finally:
            p.terminate();p.wait()
if __name__=="__main__": asyncio.run(main())
