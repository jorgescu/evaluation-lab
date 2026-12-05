import unittest
from pathlib import Path
import tempfile
import zipfile
import os
import json
import math
import hashlib
import sys
from unittest.mock import patch
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import engine as en
import design as de
import alchemy
import benchmarks as fan
import harbor_local as hb
from build import from_archive, load, render
from exchange import project
from educational.residual.tests.grade import grade


class Ledger(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name)
        self.e = en.Engine(self.home)
        self.addCleanup(self.e.db.close)
        self.d = de.spec("attention", 42)

    def test_hash(self):
        self.assertEqual(de.digest({"x": 2}), hashlib.sha256(b'{"x":2}').hexdigest())
        with self.assertRaises(ValueError):
            de.dump(float("nan"))

    def test_closed_manifest(self):
        for field, value in [
            ("commit", "../"),
            ("seed", True),
            ("tool", "cat"),
            ("parameter", {"context": 100000}),
            ("budget", {}),
            ("kind", "official_result"),
            ("dataset_sha256", "0"),
        ]:
            with self.assertRaises(ValueError):
                self.e.queue(dict(self.d, **{field: value}))

    def test_no_path_traversal(self):
        with self.assertRaises(ValueError):
            self.e.bundle("../key.jsonl")
        (self.home / "untrusted").symlink_to("/etc")
        with self.assertRaises(ValueError):
            en.Engine(self.home)

    def test_redaction_idempotence_and_replay(self):
        i = self.e.queue(self.d)
        self.assertEqual(i, self.e.queue(self.d))
        with patch.dict(os.environ, SECRET_TEST="do_not_export_this"):
            self.e.work()
        b = self.e.bundle(i)
        self.assertNotIn(b"do_not_export_this", de.dump(b))
        self.assertEqual([x["state"] for x in b["log"]], en.FLOW)
        self.assertEqual(en.stable(b), en.stable(en.execute(self.d)))
        self.e.move(i, "Archived", "operator")
        self.assertEqual(self.e.bundle(i)["sha256"], b["sha256"])

    def test_transition(self):
        i = self.e.queue(self.d)
        with self.assertRaises(ValueError):
            self.e.move(i, "Verified", "skip")
        with self.assertRaises(ValueError):
            self.e.queue(self.d, [i])

    def test_cancel_dependency_retry_budget(self):
        i = self.e.queue(self.d)
        j = self.e.queue(de.spec("heat", 17), [i])
        self.e.move(i, "Cancelled", "stop")
        self.e.work()
        self.assertEqual(self.e.get(j)["status"], "Failed")
        self.e.move(j, en.FLOW[5], "retry")
        self.e.work()
        with self.assertRaises(ValueError):
            self.e.move(j, en.FLOW[5], "retry")

    def test_recovery(self):
        i = self.e.queue(self.d)
        self.e.move(i, en.FLOW[6], "interrupted")
        self.e.work()
        self.assertEqual(self.e.get(i)["status"], "Failed")
        self.e.move(i, en.FLOW[5], "retry")
        self.e.work()
        self.assertTrue(self.e.bundle(i)["verification"]["replayed"])

    def test_interrupt(self):
        with self.assertRaises(InterruptedError):
            en.execute(self.d, abort=lambda: True)

    def test_timeout(self):
        with self.assertRaises(TimeoutError):
            en.execute(self.d, timeout=0)

    def test_artifact_integrity(self):
        i = self.e.queue(self.d)
        self.e.work()
        path = self.home / (i + ".zip")
        with zipfile.ZipFile(path, "a") as z:
            z.writestr("../key.jsonl", b"bad")
        with self.assertRaises(ValueError):
            self.e.bundle(i)
        with self.assertRaises(ValueError):
            en.read_bundle(path)

    def test_no_foreign_code(self):
        with self.assertRaises(KeyError):
            de.spec("shell", 1)
        with self.assertRaises(ValueError):
            fan.read(self.home, "../outside")
        (self.home / "README.md").write_text("other")
        with self.assertRaises(ValueError):
            fan.read(self.home, "README.md")


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = from_archive(ROOT / "recordings.zip")
        cls.runs = cls.data["runs"]

    @unittest.skipUnless(
        importlib.util.find_spec("jsonschema"), "Install optional schema checker"
    )
    def test_schema(self):
        import jsonschema

        jsonschema.validate(json.loads(de.dump(self.data)), load("science.schema.json"))

    def test_graph(self):
        g = self.data["graph"]
        seen = {g["root"]}
        for _ in range(12):
            for a, _, c, src in g["edges"]:
                self.assertTrue(src)
                if seen.intersection([a, c]):
                    seen.update([a, c])
        self.assertEqual(set(g["nodes"]), seen)
        self.assertEqual({n["level"] for n in g["nodes"].values()}, set(range(7)))
        self.assertTrue(any(rel == "challenges" for _, rel, _, _ in g["edges"]))

    def test_coverage(self):
        self.assertEqual(len(self.runs), len(de.PROTOCOLS) * 6)
        self.assertTrue(all(x["n"] == x["pairs"] == 3 for x in self.data["comparison"]))
        for k in de.PROTOCOLS:
            g = [x for x in self.runs if x["experiment"]["algorithm"] == k]
            self.assertEqual(len({b["experiment"]["id"] for b in g}), 6)
            if k != "decode":
                self.assertGreater(
                    len({b["experiment"]["dataset_sha256"] for b in g}), 1
                )

    def test_scientific_controls(self):
        for b in self.runs:
            d = b["experiment"]
            m = {k: x["value"] for k, x in b["metrics"].items()}
            en.evaluate(d, b)
            if d["algorithm"] == "decode":
                self.assertAlmostEqual(
                    m["coverage_radius"], math.sqrt(math.log(800) / 8192)
                )
            if d["algorithm"] == "attention":
                self.assertLess(m["kernel_error"], 1e-10)
                self.assertGreater(m["softmax_rmse"], 0)
            if d["algorithm"] == "grok":
                self.assertEqual(m["delayed_event"], 0)
            if d["algorithm"] == "heat":
                self.assertGreater(m["shift_rmse"], m["within_rmse"])
            if d["algorithm"] == "place":
                self.assertEqual(m["overlap"] + m["outside"], 0)

    def test_live_replay(self):
        for k in de.PROTOCOLS:
            d = de.spec(k, 7)
            one = en.execute(d)
            en.evaluate(d, one)
            self.assertEqual(en.stable(one), en.stable(en.execute(d)))

    def test_exchange(self):
        for b in self.runs:
            x = project(b)
            self.assertEqual(x["claim"]["type"], "computational")
            if "field" in x:
                self.assertEqual(len(x["field"]["grid"]), 33)
            if "geometry" in x:
                self.assertEqual(x["geometry"]["overlap"], 0)

    def test_registry_gate(self):
        tasks = self.data["registry"]["tasks"]
        self.assertEqual(set(self.data["references"]), {t["id"] for t in tasks})
        self.assertEqual(len(tasks), sum(p.endswith("task.toml") for p in fan.LOCK))
        self.assertTrue(all(not fan.preflight(t)["allowed"] for t in tasks))
        self.assertEqual(fan.classify({}), "Unknown or unverified")
        self.assertEqual(fan.classify({"gpus": 0}), "CPU-compatible")

    def test_harbor_contract(self):
        self.assertEqual(
            hb.config(ROOT / "educational/residual", Path("jobs"))[
                "n_concurrent_trials"
            ],
            1,
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "mass.json"
            for text, expected in [
                ("[0.675,0,0,0.325]", 1),
                ("[0,0,0,1]", 0),
                ("NaN", 0),
                ("false", 0),
            ]:
                p.write_text(text)
                self.assertEqual(grade(p), expected)
            p.write_text('{"exception_info":{"exception_type":"TimeoutError"}}')
            self.assertEqual(hb.ingest(p)["status"], "timeout")
        trials = self.data["external"]["harbor"]["trials"]
        self.assertEqual(
            {t["agent"]: t["reward"] for t in trials}, {"oracle": 1, "nop": 0}
        )
        self.assertTrue(
            all(t["mode"] == "separate" and t["artifact_sha256"] for t in trials)
        )

    def test_alchemy_isolation(self):
        calls = []

        def empty(messages):
            calls.append(messages)
            return ""

        self.assertEqual(alchemy.ask_once(empty, "s", "u"), ("", 2))
        self.assertEqual(calls[0], calls[1])
        self.assertIsNot(calls[0], calls[1])
        self.assertEqual(
            alchemy.ask_once(lambda m: "invalid", "s", "u"), ("invalid", 1)
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "alchemy").mkdir()
            (p / "alchemy/key.jsonl").touch()
            with self.assertRaises(ValueError):
                alchemy.infer(p, p / "out", "sha256:" + "0" * 64)

    def test_public_build(self):
        a = render(self.data)
        self.assertEqual(a, render(self.data))
        self.assertIn(b'data-token=""', a)
        encoded = de.dump(self.data)
        for forbidden in (
            b'"prompt":',
            b'"reply":',
            b'"counted_pairs":',
            b"PRIVATE KEY-----",
        ):
            self.assertNotIn(forbidden, encoded)

    @unittest.skipUnless(
        os.environ.get("FML_ROOT"), "Private pinned corpus not mounted"
    )
    def test_private_adapters(self):
        root = Path(os.environ["FML_ROOT"])
        self.assertEqual(fan.registry(root), self.data["registry"])
        report = alchemy.fixtures(root)
        for k in ["permuted", "damaged", "absent"]:
            self.assertEqual(
                report[k]["groups"], self.data["external"]["alchemy"][k]["groups"]
            )
            self.assertIsNone(report[k]["statistical_prediction"])
