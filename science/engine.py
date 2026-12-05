"""Single-slot POSIX experiment executor. No shell, external workloads or LLMs."""

import argparse
import fcntl
import json
import re
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from datetime import datetime, UTC

if __name__ == "__main__" and sys.flags.isolated:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import ROOT, PROTOCOLS, validate, dump, digest, spec
from verify import evaluate, stable

FLOW = [
    "Question registered",
    "Hypothesis proposed",
    "Protocol specified",
    "Budget approved",
    "Environment prepared",
    "Experiment queued",
    "Experiment running",
    "Experiment completed",
    "Verification pending",
    "Verified",
]
ROLES = [
    "Planner",
    "Hypothesis curator",
    "Protocol registry",
    "Budget policy",
    "Environment checker",
    "Scheduler",
    "Runner",
    "Runner",
    "Evaluator",
    "Reproducibility auditor",
]
TERMINAL = ["Verified", "Rejected", "Inconclusive", "Failed", "Cancelled"]
COMMAND = "python -I -B engine.py worker"
MAX_JOBS = 128
FILES = [
    "experiment.json",
    "environment.json",
    "metrics.json",
    "state.json",
    "verification.json",
    "provenance.json",
    "log.json",
    "README.md",
    "claim.json",
]


def safe_id(i):
    if not re.fullmatch("[a-f0-9]{24}", i):
        raise ValueError("Invalid ID")
    return i


def now():
    return datetime.now(UTC).isoformat()


def allowed(a, b):
    if a is None:
        return b == FLOW[0]
    if a in FLOW[:-1] and b == FLOW[FLOW.index(a) + 1]:
        return True
    if b == "Cancelled" and a in FLOW[:-1]:
        return True
    if b == "Failed" and a in FLOW[5:9]:
        return True
    if a == FLOW[8] and b in ("Rejected", "Inconclusive"):
        return True
    if b == FLOW[5] and a == "Failed":
        return True
    return b == "Archived" and a in TERMINAL


def claim(d, v):
    p = d["protocol"]
    return dict(
        id="c-" + d["id"],
        statement=p["hypothesis"],
        type="computational",
        equation=p["equation"],
        requires=p["dataset"],
        falsifier="Failure of this criterion. " + p["criteria"],
        review="manual interpretation",
        parameterOrigin="Local protocol " + d["id"] + " · " + v["finding"],
    )


def package(d, out, v, events, deps, replay):
    prov = dict(
        version=1,
        kind=d["kind"],
        id=d["id"],
        commit=d["commit"],
        source=d["code"],
        input=d["dataset_sha256"],
        model=None,
        code_changes=[],
        command=COMMAND,
        verifier="verify.py + fresh worker replay",
        usage=out["usage"],
        replay=replay,
        dependencies=deps,
        criticism=d["protocol"]["limitations"],
        revision=d["protocol"]["revision"],
    )
    parts = [
        d,
        d["environment"],
        out["metrics"],
        out["state"],
        v,
        prov,
        events,
        "Local educational experiment. From science/ run python engine.py reproduce <bundle.zip>.\n"
        + d["protocol"]["limitations"]
        + "\n",
        claim(d, v),
    ]
    b = {
        name: obj.encode() if name.endswith(".md") else dump(obj)
        for name, obj in zip(FILES, parts)
    }
    b["hashes.json"] = dump({k: digest(data) for k, data in b.items()})
    return b


def read_bundle(path, expected=None):
    if path.is_symlink() or path.stat().st_size > 2**21:
        raise ValueError("Invalid bundle")
    if expected and digest(path.read_bytes()) != expected:
        raise ValueError("Ledger digest mismatch")
    with zipfile.ZipFile(path) as z:
        if (
            sorted(z.namelist()) != sorted(FILES + ["hashes.json"])
            or sum(x.file_size for x in z.infolist()) > 2**21
        ):
            raise ValueError("Unexpected member or size")
        hashes = json.loads(z.read("hashes.json"))
        if hashes != {k: digest(z.read(k)) for k in FILES}:
            raise ValueError("Corrupted package")
        data = {k[:-5]: json.loads(z.read(k)) for k in FILES if k.endswith(".json")}
    d = data["experiment"]
    v = evaluate(d, data)
    if data["verification"] != dict(v, replayed=True) or data["claim"] != claim(d, v):
        raise ValueError("Inconsistent verification")
    data["hashes"] = hashes
    data["sha256"] = digest(path.read_bytes())
    return data


def cpu_model():
    path = Path("/proc/cpuinfo")
    return (
        next(
            (
                line.partition(":")[-1].strip()
                for line in path.read_text().splitlines()
                if line.startswith("model name")
            ),
            "unknown",
        )
        if path.is_file()
        else "unknown"
    )


def portable(b):
    import numpy as np

    d = b["experiment"]
    k, seed, v = validate(d, False)
    local = spec(k, seed, v)
    result = execute(local)
    if evaluate(local, result)["criterion_met"] != b["verification"]["criterion_met"]:
        raise ValueError("Conclusion changed")
    for name, m in b["metrics"].items():
        if m["unit"] not in ("s", "symbols/s"):
            np.testing.assert_allclose(
                result["metrics"][name]["value"], m["value"], atol=1e-8, rtol=1e-6
            )
    print("Portable metric agreement only")


def worker():
    from methods import experiment

    d = json.load(sys.stdin)
    t = time.perf_counter()
    out = experiment(d)
    ru = resource.getrusage(resource.RUSAGE_SELF)
    out["usage"] = dict(
        cpu_s=ru.ru_utime + ru.ru_stime,
        wall_s=time.perf_counter() - t,
        peak_kib=ru.ru_maxrss,
        cpu_model=cpu_model(),
        energy_j=None,
        services_eur=0,
    )
    sys.stdout.buffer.write(dump(out))


def limits():
    for key, limit in [
        (resource.RLIMIT_CPU, 30),
        (resource.RLIMIT_AS, 2**30),
        (resource.RLIMIT_FSIZE, 2**21),
        (resource.RLIMIT_CORE, 0),
    ]:
        resource.setrlimit(key, (limit, limit))


def execute(d, abort=lambda: False, timeout=60):
    validate(d)
    with (
        tempfile.TemporaryDirectory() as tmp,
        tempfile.TemporaryFile() as inp,
        tempfile.TemporaryFile() as out,
    ):
        inp.write(dump(d))
        inp.seek(0)
        start = time.monotonic()
        with subprocess.Popen(
            [sys.executable, "-I", "-B", str(ROOT / "engine.py"), "worker"],
            cwd=tmp,
            stdin=inp,
            stdout=out,
            stderr=subprocess.DEVNULL,
            preexec_fn=limits,
            env=dict(
                OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
            ),
        ) as proc:
            try:
                while proc.poll() is None:
                    if abort():
                        raise InterruptedError()
                    if time.monotonic() - start > timeout:
                        raise TimeoutError()
                    time.sleep(0.02)
                if proc.returncode:
                    raise RuntimeError("Worker exit " + str(proc.returncode))
            finally:
                if proc.poll() is None:
                    proc.kill()
        out.seek(0)
        return json.load(out)


class Engine:
    def __init__(self, home):
        self.home = Path(home)
        self.home.mkdir(exist_ok=True, mode=0o700)
        if self.home.is_symlink() or any(x.is_symlink() for x in self.home.iterdir()):
            raise ValueError("Unsafe ledger")
        self.db = sqlite3.connect(self.home / "ledger.sqlite", timeout=15)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,spec BLOB,deps BLOB,status TEXT,hash TEXT);
            CREATE TABLE IF NOT EXISTS events(id TEXT,time TEXT,state TEXT,role TEXT,detail TEXT);
        """)

    def get(self, i):
        row = self.db.execute("select * from jobs where id=?", (safe_id(i),)).fetchone()
        if row is None:
            raise ValueError("Unknown job")
        return row

    def events(self, i):
        return [
            dict(x)
            for x in self.db.execute(
                "select * from events where id=? order by rowid", (i,)
            )
        ]

    def _move(self, i, b, detail):
        a = self.get(i)["status"]
        if not allowed(a, b):
            raise ValueError("Illegal transition")
        role = ROLES[FLOW.index(b)] if b in FLOW else "Engine"
        self.db.execute(
            "insert into events values(?,?,?,?,?)", (i, now(), b, role, detail)
        )
        self.db.execute("update jobs set status=? where id=?", (b, i))

    def move(self, i, b, detail):
        with self.db:
            self.db.execute("begin immediate")
            if b == FLOW[5] and sum(e["state"] == b for e in self.events(i)) >= 2:
                raise ValueError("Retry budget exhausted")
            self._move(i, b, detail)

    def queue(self, d, deps=()):
        validate(d)
        i = d["id"]
        if len(deps) > MAX_JOBS:
            raise ValueError("Too many parents")
        deps = sorted(set(deps))
        with self.db:
            self.db.execute("begin immediate")
            for parent in deps:
                self.get(parent)
            if self.db.execute("select 1 from jobs where id=?", (i,)).fetchone():
                if self.get(i)["deps"] != dump(deps):
                    raise ValueError("Conflicting dependencies")
                return i
            if self.db.execute("select count(*) from jobs").fetchone()[0] >= MAX_JOBS:
                raise ValueError("Ledger full")
            self.db.execute(
                "insert into jobs values(?,?,?,NULL,NULL)", (i, dump(d), dump(deps))
            )
            p = d["protocol"]
            for b, detail in zip(
                FLOW,
                [
                    p["question"],
                    p["hypothesis"],
                    p["criteria"],
                    "Local fixed cap per invocation",
                    d["environment"]["machine"],
                    "Parents must have verified artifacts",
                ],
            ):
                self._move(i, b, detail)
        return i

    def status(self):
        return [
            dict(
                id=row["id"],
                status=row["status"],
                parents=json.loads(row["deps"]),
                sha256=row["hash"],
                events=self.events(row["id"]),
            )
            for row in self.db.execute("select * from jobs order by rowid")
        ]

    def bundle(self, i):
        row = self.get(i)
        if not row["hash"]:
            raise ValueError("No verified artifact")
        b = read_bundle(self.home / (i + ".zip"), row["hash"])
        if b["experiment"]["id"] != i:
            raise ValueError("Identity mismatch")
        return b

    def work(self):
        with (self.home / "slot").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for job in self.status():
                i = job["id"]
                if job["status"] in FLOW[6:9]:
                    self.move(
                        i, "Failed", "Worker interrupted. Explicit retry available."
                    )
                if job["status"] != FLOW[5]:
                    continue
                try:
                    for dep in job["parents"]:
                        self.bundle(dep)
                    self._run(i, job["parents"])
                except Exception as err:
                    if self.get(i)["status"] not in TERMINAL + ["Archived"]:
                        self.move(
                            i,
                            "Failed",
                            type(err).__name__
                            + (
                                " · dependency or bundle error"
                                if self.get(i)["status"] == FLOW[5]
                                else " · execution error"
                            ),
                        )

    def _run(self, i, deps):
        d = json.loads(self.get(i)["spec"])
        self.move(i, FLOW[6], COMMAND)
        abort = lambda: self.get(i)["status"] in ("Cancelled", "Archived")
        result = execute(d, abort)
        self.move(i, FLOW[7], stable(result))
        self.move(i, FLOW[8], "Analytical controls and fresh process · " + COMMAND)
        try:
            v = evaluate(d, result)
        except ValueError:
            self.move(i, "Rejected", "Scientific invariant failed")
            return
        second = execute(d, abort)
        if stable(second) != stable(result):
            self.move(i, "Inconclusive", "Deterministic replay mismatch")
            return
        with self.db:
            self.db.execute("begin immediate")
            self._move(i, "Verified", v["check"] + " · " + v["finding"])
            b = package(
                d, result, dict(v, replayed=True), self.events(i), deps, second["usage"]
            )
            path = self.home / (i + ".zip")
            with tempfile.NamedTemporaryFile(dir=self.home, delete=False) as temp:
                with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as z:
                    for name, blob in b.items():
                        z.writestr(name, blob)
            p = Path(temp.name)
            try:
                archived = read_bundle(p)
                p.replace(path)
                self.db.execute(
                    "update jobs set hash=? where id=?", (archived["sha256"], i)
                )
            finally:
                p.unlink(missing_ok=True)


def compare(runs):
    """Descriptive effects within method. Pareto cost uses noisy observed CPU seconds."""
    import statistics as st

    table = []
    for k, p in PROTOCOLS.items():
        rows = [x for x in runs if x["experiment"]["algorithm"] == k]
        if not rows:
            continue

        def point(x):
            q = x["metrics"][p["primary"]]
            return (
                q["value"] * (-1 if q["direction"] == "max" else 1),
                x["provenance"]["usage"]["cpu_s"],
            )

        def dominates(x, y):
            return point(x) != point(y) and all(
                a <= b for a, b in zip(point(x), point(y))
            )

        base = {
            x["experiment"]["seed"]: x["metrics"][p["primary"]]["value"]
            for x in rows
            if x["experiment"]["parameter"][p["knob"]] == p["values"][0]
        }
        for param in p["values"]:
            group = [
                x for x in rows if x["experiment"]["parameter"][p["knob"]] == param
            ]
            if not group:
                continue
            vals = [x["metrics"][p["primary"]]["value"] for x in group]
            diffs = [
                v - base[x["experiment"]["seed"]]
                for x, v in zip(group, vals)
                if x["experiment"]["seed"] in base
            ]
            table.append(
                dict(
                    method=k,
                    parameter=param,
                    n=len(vals),
                    mean=st.mean(vals),
                    sd=st.stdev(vals) if len(vals) > 1 else None,
                    paired_delta=st.mean(diffs) if diffs else None,
                    pairs=len(diffs),
                    frontier=[
                        x["experiment"]["id"]
                        for x in group
                        if not any(dominates(y, x) for y in rows)
                    ],
                )
            )
    return table


def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=[
            "spec",
            "queue",
            "work",
            "cancel",
            "retry",
            "archive",
            "status",
            "suite",
            "verify",
            "reproduce",
            "compare",
            "export",
        ],
    )
    parser.add_argument("argument", nargs="?")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--value", type=float)
    parser.add_argument("--after", nargs="+", default=[])
    parser.add_argument("--portable", action="store_true")
    parser.add_argument("--home", default="runs")
    a = parser.parse_args()
    c, arg = a.command, a.argument
    if c == "spec":
        print(dump(spec(arg, a.seed, a.value)).decode())
        return
    if c in ("verify", "reproduce"):
        b = read_bundle(Path(arg))
        if c == "reproduce" and a.portable:
            portable(b)
        elif c == "reproduce" and stable(execute(b["experiment"])) != stable(b):
            raise SystemExit("Replay mismatch")
        print(c, b["sha256"], b["verification"]["finding"])
        return
    e = Engine(a.home)
    if c == "queue":
        print(e.queue(json.loads(Path(arg).read_bytes()), a.after))
    if c == "status":
        print(dump(e.status()).decode())
    if c in ("cancel", "retry", "archive"):
        e.move(
            arg,
            dict(cancel="Cancelled", retry=FLOW[5], archive="Archived")[c],
            "Operator request",
        )
    if c == "suite":
        for k, p in PROTOCOLS.items():
            for seed in [7, 19, 43]:
                first = e.queue(spec(k, seed))
                e.queue(spec(k, seed, p["values"][1]), [first])
    if c in ("suite", "work"):
        e.work()
        for x in e.status():
            print(x["id"], x["status"])
        if any(
            x["status"] in ("Failed", "Rejected", "Inconclusive") for x in e.status()
        ):
            sys.exit(1)
    if c in ("export", "compare"):
        jobs = e.status()
        runs = [e.bundle(j["id"]) for j in jobs if j["sha256"]]
        if c == "compare":
            print(json.dumps(compare(runs), indent=2))
        else:
            with zipfile.ZipFile(arg, "x", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("jobs.json", dump(jobs))
                for j in jobs:
                    if j["sha256"]:
                        name = j["id"] + ".zip"
                        archive.write(e.home / name, name)


if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        worker()
    else:
        cli()
