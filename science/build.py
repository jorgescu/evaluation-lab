"""Deterministic, self-contained HTML from checked local educational bundles."""

import base64
import gzip
import json
from pathlib import Path
import sys
import tempfile
import zipfile
from atlas import landscape
from design import ROOT, PROTOCOLS, digest, dump
from engine import read_bundle, compare, safe_id, MAX_JOBS


PINS = json.loads((ROOT / "release-pins.json").read_bytes())


def load(name):
    data = (ROOT / name).read_bytes()
    if name in PINS and digest(data) != PINS[name]:
        raise ValueError("Release asset changed")
    return json.loads(data)


def dataset(runs, jobs):
    registry = load("registry.json")
    return dict(
        version=1,
        protocols=PROTOCOLS,
        runs=runs,
        jobs=jobs,
        comparison=compare(runs),
        registry=registry,
        references=load("references.json"),
        graph=landscape(registry, runs),
        external=dict(
            harbor=load("harbor-evidence.json"), alchemy=load("alchemy-evidence.json")
        ),
    )


def record(path, sha):
    b = read_bundle(path, sha)
    if b["experiment"]["kind"] != "local_education":
        raise ValueError("Private data denied")
    b["binary"] = base64.b64encode(path.read_bytes()).decode()
    return b


def from_archive(path):
    path = Path(path)
    if path.is_symlink() or path.stat().st_size > 32 * 1024**2:
        raise ValueError("Unsafe archive")
    if (
        path.name == "recordings.zip"
        and digest(path.read_bytes()) != PINS["recordings.zip"]
    ):
        raise ValueError("Unreviewed release archive")
    runs = []
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as tmp:
        if (
            any(x.file_size > 2**21 for x in z.infolist())
            or len(z.infolist()) > MAX_JOBS + 1
        ):
            raise ValueError("Exceeded input budget")
        jobs = json.loads(z.read("jobs.json"))
        ids = [safe_id(j["id"]) for j in jobs]
        if len(ids) != len(set(ids)) or len(ids) > MAX_JOBS:
            raise ValueError("Duplicate or too many IDs")
        expected = ["jobs.json"] + [j["id"] + ".zip" for j in jobs if j["sha256"]]
        if sorted(z.namelist()) != sorted(expected):
            raise ValueError("Unexpected file")
        for j in jobs:
            if not set(j["parents"]).issubset(ids):
                raise ValueError("Unknown parent")
            if not j["sha256"]:
                continue
            name = j["id"] + ".zip"
            p = Path(tmp) / name
            p.write_bytes(z.read(name))
            b = record(p, j["sha256"])
            if (
                b["experiment"]["id"] != j["id"]
                or b["provenance"]["dependencies"] != j["parents"]
            ):
                raise ValueError("Wrong job identity")
            runs.append(b)
    return dataset(runs, jobs)


def local(e):
    jobs = e.status()
    return dataset(
        [record(e.home / (j["id"] + ".zip"), j["sha256"]) for j in jobs if j["sha256"]],
        jobs,
    )


def render(payload, token=""):
    body = dump(payload)
    html = (ROOT / "web/page.html").read_text()
    for name, content in [
        ("STYLE", (ROOT / "web/style.css").read_text()),
        ("SCRIPT", (ROOT / "web/app.js").read_text()),
        ("TOKEN", token),
        ("DIGEST", digest(body)),
        ("DATA", base64.b64encode(gzip.compress(body, mtime=0)).decode()),
    ]:
        html = html.replace("@@" + name + "@@", content)
    return html.encode()


if __name__ == "__main__":
    file = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "recordings.zip"
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    content = render(from_archive(file))
    (out / "index.html").write_bytes(content)
    print("Static HTML", len(content), "bytes · SHA-256", digest(content))
