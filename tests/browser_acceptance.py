"""Independent UI checks against per-row synthetic labels and probabilities."""

import argparse
from datetime import datetime, timezone
import json
from math import isclose
from pathlib import Path
from playwright.sync_api import expect, sync_playwright


def verify(page, url, folder):
    report = json.loads((folder / "report.json").read_bytes())
    predictions = json.loads((folder / "predictions.json").read_bytes())
    errors = []
    requests = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: requests.append(r.url))
    page.set_viewport_size({"width": 1440, "height": 1080})
    page.goto(url)
    expect(page.locator("h1")).to_have_text("Split comparison")
    rows = report["dataset"]["rows"]
    expect(page.locator("#datasetSize")).to_contain_text(f"{rows:,} rows")
    fp_cost = report["design"]["fp_cost"]
    fn_cost = report["design"]["fn_cost"]
    cases = threshold_checks = 0
    for cohort in ["test", "audit"]:
        page.locator("#cohort").select_option(cohort)
        for group, other in [
            ("random", "temporal"),
            ("temporal", "group"),
            ("group", "random"),
        ]:
            page.locator("#armA").select_option(group)
            page.locator("#armB").select_option(other)
            for variant in ["prior", "raw", "calibrated"]:
                page.locator("#variant").select_option(variant)
                for side, arm in [("A", group), ("B", other)]:
                    result = report["arms"][arm]["cohorts"][cohort][variant]
                    for metric, v in result["metrics"].items():
                        label = "—" if v["value"] is None else f"{v['value']:.3f}"
                        expect(
                            page.locator(f'#scores{side} [data-metric="{metric}"] dd')
                        ).to_have_text(label)
                    circle = page.locator(f"#chart{side} circle").first
                    circle.focus()
                    expect(page.locator("#bin" + side)).to_have_text(
                        circle.get_attribute("aria-label")
                    )
                    expect(page.locator("#binTable" + side + " tr")).to_have_count(8)
                for threshold in [0, 20, 47, 100]:
                    page.locator("#threshold").fill(str(threshold))
                    table = page.locator("#counts tr").evaluate_all(
                        "(rows)=>rows.map(r=>Array.from(r.cells).slice(1).map(c=>c.textContent))"
                    )
                    for col, key in enumerate((group, other)):
                        d = predictions[key][cohort]
                        pairs = list(
                            zip(
                                d["y"],
                                [p >= threshold / 100 for p in d[variant]],
                                strict=True,
                            )
                        )
                        tp = sum(y == 1 and h for y, h in pairs)
                        fp = sum(y == 0 and h for y, h in pairs)
                        fn = sum(y == 1 and not h for y, h in pairs)
                        tn = len(pairs) - tp - fp - fn
                        assert [int(r[col]) for r in table[:4]] == [tp, fp, fn, tn]
                        cost = fp_cost * fp + fn_cost * fn
                        assert isclose(float(table[4][col]), cost, rel_tol=1e-12)
                        assert abs(float(table[5][col]) - 100 * cost / len(pairs)) <= 0.005001
                        threshold_checks += 1
                cases += 1
    for control in ["fpCost", "fnCost"]:
        field = page.locator("#" + control)
        assert field.evaluate("e => e.validity.valid")
        old_cost = field.input_value()
        for value in ["", "0", "0.01", "101"]:
            field.fill(value)
            expect(field).to_have_attribute("aria-invalid", "true")
            expect(page.locator("#costError")).to_be_visible()
            expect(page.locator("#counts tr")).to_have_count(0)
            expect(page.locator("#costPlot svg")).to_have_count(0)
        for value in ["0.1", "2.5", "100", old_cost]:
            field.fill(value)
            expect(field).to_have_attribute("aria-invalid", "false")
            expect(page.locator("#costError")).to_be_hidden()
            expect(page.locator("#counts tr")).to_have_count(6)
            expect(page.locator("#costPlot svg")).to_have_count(1)
    # Configurable cost matrix: UI recomputes totals from the stored outcome counts
    page.locator("#cohort").select_option("audit")
    page.locator("#armA").select_option("random")
    page.locator("#armB").select_option("temporal")
    page.locator("#variant").select_option("raw")
    page.locator("#fpCost").fill("2.5")
    page.locator("#fnCost").fill("0.5")
    page.locator("#threshold").fill("37")
    expect(page.locator("#costRatio")).to_have_text(
        "False alarm ×2.5 · Missed event ×0.5"
    )
    table = page.locator("#counts tr").evaluate_all(
        "(rows)=>rows.map(r=>Array.from(r.cells).slice(1).map(c=>c.textContent))"
    )
    d = predictions["random"]["audit"]
    pairs = list(zip(d["y"], [p >= 0.37 for p in d["raw"]], strict=True))
    fp = sum(y == 0 and h for y, h in pairs)
    fn = sum(y == 1 and not h for y, h in pairs)
    cost = 2.5 * fp + 0.5 * fn
    assert abs(float(table[4][0]) - cost) < 1e-9
    assert abs(float(table[5][0]) - 100 * cost / len(pairs)) <= 0.005001
    page.locator("#policy").click()
    expect(page.locator("#thresholdValue")).to_have_text("0.20")
    with page.expect_download() as downloaded:
        page.locator("#download").click()
    assert json.loads(Path(downloaded.value.path()).read_bytes()) == report
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= 390")
    if url.startswith("file:"):
        assert not any(r.startswith(("http:", "https:")) for r in requests)
    assert not errors, errors
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "protocol_cohort_model_selections": cases,
        "paired_panel_threshold_checks": threshold_checks,
        "metrics_per_panel": 4,
        "thresholds": [0, 0.2, 0.47, 1],
        "keyboard_bin_evidence": True,
        "export_matches_report": True,
        "mobile_width_px": 390,
        "js_errors": len(errors),
        "offline_no_external_requests": True if url.startswith("file:") else None,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--experiment", required=True, type=Path)
    p.add_argument("--chromium")
    p.add_argument("--out", type=Path, required=True)
    arg = p.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=arg.chromium)
        receipt = verify(
            browser.new_page(),
            (arg.experiment / "index.html").resolve().as_uri(),
            arg.experiment,
        )
        arg.out.write_text(json.dumps(receipt, indent=2) + "\n")
        print(json.dumps(receipt))
        browser.close()
