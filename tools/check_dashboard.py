"""Exercise offline interaction with a disposable Chromium profile."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright


def check() -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--disable-background-networking"])
        page = browser.new_page(viewport={"width": 1350, "height": 900}, offline=True)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(5000)
        page.goto(Path("build/dashboard.html").resolve().as_uri())
        page.screenshot(path="build/overview.png", full_page=True)
        page.click("#play")
        assert "Pause" in page.inner_text("#play")
        page.click("#play")
        for _ in range(3):
            page.click("#next")
        assert page.inner_text("#price") == "Missing"
        page.screenshot(path="build/failure.png", full_page=True)
        page.get_by_text("GET /shipping", exact=True).click()
        assert "standard" in page.inner_text("#target")
        page.click("#next")
        assert page.inner_text("#price") == "$29.00"
        page.click("#next")
        assert "fresh copy" in page.inner_text("#headline")
        page.click("#diff")
        with page.expect_download() as event:
            page.click("#download")
        assert "status_code=200" in event.value.path().read_text()
        page.keyboard.press("Escape")
        page.set_input_files(
            "#file",
            {"name": "bad.json", "mimeType": "application/json", "buffer": b"{}"},
        )
        page.get_by_text("Could not match", exact=False).wait_for()
        page.evaluate("""() => {
            const a={id:sample.ids[0],status:200,body:{total:29,shipping:4}};
            const b={...a,body:[{shipping:4,total:29},200]};
            const history=[0,1,2].map(i=>({stage:i===2?"patched":"staged",passed:i?2:1,
                 sha256:i?sample.final:sample.first,differences:i?[]:[[a,b]]}));
            const report={history,checks:{"Flask replay":"passed",staged:"passed",patched:"passed"},
                status:"passed",source:sample.source,target_sha256:sample.final,cases:2,
                attempts:3,skipped_routes:0,repairs:[{case:a.id,before:sample.first,after:sample.final}]};
            if(!matches(report))throw Error("Equivalent JSON key order rejected");
            b.body[0].shipping=5;
            if(matches(report))throw Error("Changed shipping accepted");
        }""")
        if len(sys.argv) > 1:
            report = Path(sys.argv[1])
            patch = report.with_name("migration.patch")
            assert event.value.path().read_bytes() == patch.read_bytes()
            page.set_input_files("#file", sys.argv[1])
            page.get_by_text("Report matches this example", exact=False).wait_for()
        for width in [320, 390, 768, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 840})
            for i in range(6):
                page.locator("nav button").nth(i).click()
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), (width, i)
                if width == 390 and i == 3:
                    page.screenshot(path="build/mobile.png", full_page=True)
        page.goto(Path("docs/inventory.html").resolve().as_uri())
        page.click("#play")
        assert page.inner_text("#play") == "Pause"
        page.click("#play")
        for width in (320, 1350):
            page.set_viewport_size({"width": width, "height": 850})
            page.reload()
            for i in range(6):
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                )
                if i == 3:
                    assert "14 / 15" in page.inner_text("strong")
                if i < 5:
                    page.click("#next")
            assert "15 / 15 again" in page.inner_text("strong")
        assert not errors, errors
        browser.close()
        print("Dashboard checks passed at five widths")


if __name__ == "__main__":
    check()
