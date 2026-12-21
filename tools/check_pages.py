"""Exercise the public walkthrough in a fresh browser without external calls."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import Page, sync_playwright


class Demo(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path not in ("/index.html", "/flask_demo.json", "/flask_blocked.json"):
            self.send_error(404)
            return
        data = (Path("dist") / self.path[1:]).read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type",
            "text/html" if self.path.endswith("html") else "application/json",
        )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def walkthrough(page: Page, url: str) -> None:
    page.clock.install()
    page.goto(url)
    page.click("#play")
    page.clock.fast_forward(13100)
    assert "Step 2" in page.inner_text("#progress")
    page.click("#play")
    page.clock.fast_forward(14000)
    assert "Step 2" in page.inner_text("#progress")
    page.click("#back")
    for width in (320, 390, 768, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 850})
        for step in range(5):
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), (width, step)
            assert page.inner_text("[aria-current=step]").endswith(
                ("Problem", "Migration", "Failure", "Repair", "Results")[step]
            )
            assert page.inner_text("#price") == ("Missing" if step == 2 else "$29.00")
            assert page.inner_text("#status") == "200 OK"
            if step == 3:
                assert "status_code=200" in page.inner_text("#trace")
            if step == 4:
                assert page.locator(".scores b").all_inner_texts() == [
                    "1 / 2",
                    "2 / 2",
                    "2 / 2",
                ]
            page.click("#next")
    page.locator("nav button").nth(4).click()
    page.click("#play")
    for _ in range(4):
        page.clock.fast_forward(13100)
    assert "Replay" in page.inner_text("#play")
    page.locator("summary").first.click()
    page.check("input")
    assert page.is_visible("#changed") and not page.is_visible("#same")
    page.get_by_text("Inspect two sample route reports").click()
    assert page.locator("a[download]").count() == 2
    for link in page.locator("a[download]").all():
        with page.expect_download() as event:
            link.click()
        file = event.value
        assert (
            file.path().read_bytes()
            == (Path("dist") / file.suggested_filename).read_bytes()
        )


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), Demo) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(args=["--disable-background-networking"])
        tab = browser.new_page()
        errors = []
        tab.on("pageerror", lambda error: errors.append(str(error)))
        tab.set_default_timeout(5000)
        walkthrough(tab, f"http://127.0.0.1:{server.server_port}/index.html")
        assert not errors, errors
        browser.close()
        server.shutdown()
        print("Five stages, five viewport widths, playback and report downloads passed")
