"""Exercise the actual static build and loopback runner. No benchmark assets needed."""

import sys
import os
import tempfile
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from engine import read_bundle
from design import PROTOCOLS
from build import from_archive


def test(br):
    site = (root / "dist/index.html").as_uri()
    page = br.new_page(reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))

    def width_ok():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            page.url
        )

    data = from_archive(root / "recordings.zip")
    page.goto(site)
    for width in (360, 1366):
        page.set_viewport_size(dict(width=width, height=900))
        for k in PROTOCOLS:
            page.goto(site + "#lab/" + k)
            expect(page.locator("h2")).to_have_text(PROTOCOLS[k]["title"])
            for i in range(page.locator("#mode option").count()):
                page.locator("#mode").select_option(index=i)
                page.locator("#cursor").press("End")
                page.locator("#cursor").press("ArrowLeft")
                width_ok()
            page.locator("#run").select_option(index=1)
            expect(page.locator("#run")).to_have_value(
                next(
                    r["experiment"]["id"]
                    for r in data["runs"]
                    if r["experiment"]["algorithm"] == k
                    and r["provenance"]["dependencies"]
                )
            )
            width_ok()
        page.goto(site + "#atlas")
        expect(page.locator(".track a")).to_have_count(len(data["registry"]["tasks"]))
        page.locator("#search").fill("nonexistentquery")
        expect(page.locator("#results")).to_contain_text("No matches")
        page.locator("#search").fill("CPU-compatible")
        page.locator("#results .node").filter(has_text="BenchmarkTask").first.click()
        expect(page.locator("main")).to_contain_text("Official run blocked")
        width_ok()
        page.get_by_text("Related study →").click()
        page.get_by_text("Open local study →").click()
        expect(page.locator("h2")).to_have_text("Chip macro placement")
        page.get_by_text("Trace this run →").click()
        expect(page.locator(".timeline>div")).to_have_count(10)
        width_ok()
        page.get_by_text("Harbor & Alchemy").click()
        expect(page.locator("main")).to_contain_text("synthetic replies")
        width_ok()
    page.goto(site + "#lab/heat")
    with page.expect_download() as artifact:
        page.locator("#download").click()
    assert read_bundle(Path(artifact.value.path()))["experiment"]["algorithm"] == "heat"
    assert page.locator("#archive").get_attribute("data-token") == ""
    expect(page.locator("#receipt")).to_have_text("SHA-256 matches ledger")
    ids = set(data["graph"]["nodes"])
    for n in data["graph"]["nodes"].values():
        if n["type"] == "BenchmarkTask":
            page.goto(site + "#atlas/" + n["id"])
            expect(page.locator("h2")).to_have_text(n["label"])
            for link in page.locator("a[href^='#atlas/']").evaluate_all(
                "links=>links.map(a=>a.hash)"
            ):
                assert link.split("/")[1] in ids
    with tempfile.TemporaryDirectory() as tmp:
        invalid = Path(tmp) / "corrupt.html"
        invalid.write_text(
            (root / "dist/index.html").read_text().replace('data-sha="', 'data-sha="0')
        )
        page.goto(invalid.as_uri())
        expect(page.locator("main")).to_contain_text("Digest mismatch")
        srv = subprocess.Popen(
            [sys.executable, str(root / "local.py"), tmp], stdout=subprocess.PIPE
        )
        try:
            assert srv.stdout.readline().startswith(b"Open")
            url = "http://127.0.0.1:8543/"
            page.goto(url)
            expect(page.locator("main")).to_contain_text("No verified runs")
            assert page.request.post(url, data={"op": "queue"}).status == 403
            assert page.request.get(url + "key.jsonl").status == 404
            page.locator("#seedInput").fill("75")
            page.locator("#launch").click()
            expect(page.locator("#facts")).to_be_visible(timeout=15000)
            expect(page.locator("#run")).to_contain_text("Seed 75")
        finally:
            srv.terminate()
            srv.wait()
    assert not errors, errors
    print(
        "PASS · Chromium",
        br.version,
        "· 360 and 1366 px, all views, task links, download, empty, tampered, loopback and execution",
    )


if __name__ == "__main__":
    with sync_playwright() as w:
        test(w.chromium.launch(executable_path=os.environ.get("CHROME")))
