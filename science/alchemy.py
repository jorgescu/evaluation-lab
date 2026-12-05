"""Private inference and scoring stages. No model or key in the public build."""

import collections
import datetime
import hashlib
import json
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile
from benchmarks import PIN, CANARY, LOCK, read


def questions(root):
    data = [
        json.loads(line) for line in read(root, "alchemy/questions.jsonl").splitlines()
    ]
    (system,) = [
        line.strip()[2:]
        for line in read(root, "alchemy/README.md").decode().splitlines()
        if line.strip().startswith("> You are answering")
    ]
    seen = collections.defaultdict(list)
    for x in data:
        g, q, o, letters = x["group"], x["question"], x["listing_order"], x["letters"]
        if not (
            g in (1, 2, 3)
            and x["id"] == q + "-" + o
            and x["canary"] == CANARY
            and x["prompt"]
            and len(set(letters)) == len(letters)
            and x["answer_line"] == ("ANSWER" if g == 3 else "ORDER")
        ):
            raise ValueError("Invalid schema")
        seen[(q, g, x["task"])].append(o)
    if any(sorted(v) != ["a", "b"] for v in seen.values()):
        raise ValueError("Invalid listing orders")
    return system, data


def ask_once(model, system, prompt):
    for attempt in range(2):
        reply = model(
            [dict(role="system", content=system), dict(role="user", content=prompt)]
        )
        if type(reply) != str:
            raise ValueError("Invalid reply type")
        if reply != "":
            break
    return reply, attempt + 1


def infer(root, output, image):
    """Local, reviewed CPU image ID. stdin messages JSON, stdout exact UTF-8 reply."""
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
        raise ValueError("Local image ID required")
    if (root / "alchemy" / "key.jsonl").exists():
        raise ValueError("Remove key from inference machine")
    system, data = questions(root)

    def model(messages):
        import resource

        def bound():
            resource.setrlimit(resource.RLIMIT_FSIZE, (65536, 65536))

        name = "alchemy-" + os.urandom(8).hex()
        env = dict(
            PATH=os.environ["PATH"],
            DOCKER_HOST="unix:///var/run/docker.sock",
            HOME="/nonexistent",
        )
        with tempfile.TemporaryFile() as out:
            try:
                subprocess.run(
                    [
                        "docker",
                        "run",
                        "--name",
                        name,
                        "--pull",
                        "never",
                        "--rm",
                        "-i",
                        "--network",
                        "none",
                        "--read-only",
                        "--user",
                        "65534",
                        "--cap-drop",
                        "ALL",
                        "--security-opt",
                        "no-new-privileges",
                        "--pids-limit",
                        "32",
                        "--cpus",
                        "1",
                        "--memory",
                        "1g",
                        "--log-driver",
                        "none",
                        image,
                    ],
                    env=env,
                    timeout=60,
                    input=json.dumps(messages).encode(),
                    stdout=out,
                    stderr=subprocess.DEVNULL,
                    preexec_fn=bound,
                    check=True,
                )
                if out.tell() >= 65536:
                    raise ValueError("Reply exceeds private logging budget")
                out.seek(0)
                return out.read().decode()
            finally:
                subprocess.run(
                    ["docker", "rm", "-f", name],
                    env=env,
                    timeout=10,
                    capture_output=True,
                )

    with open(
        os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as stream:
        for x in data:
            reply, n = ask_once(model, system, x["prompt"])
            print(
                json.dumps(
                    dict(
                        id=x["id"],
                        reply=reply,
                        attempts=n,
                        model=image,
                        utc=datetime.datetime.now(datetime.UTC).isoformat(),
                    )
                ),
                file=stream,
                flush=True,
            )


def score(root, answers, fixture=False):
    if answers.is_symlink() or answers.stat().st_size > 32 * 1024**2:
        raise ValueError("Invalid input")
    raw = answers.read_bytes()
    records = [json.loads(x) for x in raw.splitlines()]
    if any(type(x.get("reply")) != str for x in records):
        raise ValueError("Invalid reply")
    models = {x.get("model") for x in records}
    if not fixture and (
        None in models
        or len(models) != 1
        or not re.fullmatch("sha256:[a-f0-9]{64}", next(iter(models)))
    ):
        raise ValueError("Require a single provenance identifier")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)
        for name in ("score.py", "key.jsonl"):
            (p / name).write_bytes(read(root, "alchemy/" + name))
        (p / "replies").write_bytes(raw)
        result = subprocess.run(
            [sys.executable, "-I", "-S", "score.py", "replies"],
            cwd=d,
            capture_output=True,
            text=True,
            env={},
            timeout=10,
        )
        if result.returncode:
            raise ValueError("Official scorer rejected input")
    lines = result.stdout.splitlines()
    count = {
        name: int(n)
        for n, name in re.findall(
            r"(\d+) (unreadable|readable|empty or missing)", lines[0]
        )
    }
    groups = {}
    for line in lines[1:4]:
        parts = line.split(" | ")

        def pair(part):
            m = re.search(r"\((\d+) of (\d+)\)", part)
            return list(map(int, m.groups())) if m else None

        groups[line[6]] = dict(
            zip(("right", "both_right", "order_agreement"), map(pair, parts))
        )
    val = lambda prefix: float(re.search(prefix + r" (-?[\d.]+)", result.stdout)[1])
    computed = "not computed" not in result.stdout
    return dict(
        revision=PIN,
        scorer=LOCK["alchemy/score.py"],
        kind="synthetic_fixture" if fixture else "unverified_model_run",
        model=None if fixture else next(iter(models)),
        scored_at=datetime.datetime.now(datetime.UTC).isoformat(),
        replies_sha256=hashlib.sha256(raw).hexdigest(),
        prompts=sum(count.values()),
        missing=count.get("empty or missing", 0),
        invalid=count.get("unreadable", 0),
        readable=count.get("readable", 0),
        groups=groups,
        score=val("FanML-Alchemy score:") if computed else None,
        statistical_prediction=val("predicted mean task score on FantasticML:")
        if computed and not fixture
        else None,
    )


def fixtures(root):
    _, rows = questions(root)
    rng = random.Random(37)
    replies = []
    for x in rows:
        choices = rng.sample(x["letters"], len(x["letters"]))
        reply = (
            "ANSWER: " + choices[0]
            if x["group"] == 3
            else "ORDER: " + " ".join(choices)
        )
        replies.append(dict(id=x["id"], reply=reply))
    report = dict(
        canary=CANARY,
        questions=len({x["question"] for x in rows}),
        settings="Seed 37 permuted labels and a damaged copy. No model. Infrastructure test only.",
    )
    with tempfile.TemporaryDirectory() as tmp:
        for label, batch in [
            ("permuted", replies),
            ("damaged", [dict(replies[0], reply="?")] + replies[2:]),
            ("absent", []),
        ]:
            p = Path(tmp) / "fixture.jsonl"
            p.write_text("".join(json.dumps(x) + "\n" for x in batch))
            report[label] = score(root, p, True)
    if (
        report["permuted"]["readable"] != len(rows)
        or report["damaged"]["invalid"] != 1
        or report["damaged"]["missing"] != 1
        or report["absent"]["score"] is not None
    ):
        raise ValueError("Scorer coverage failed")
    return report


if __name__ == "__main__":
    command, root, *args = sys.argv[1:]
    if command == "fixture":
        print(json.dumps(fixtures(Path(root))))
    elif command == "infer":
        infer(Path(root), Path(args[0]), args[1])
    elif command == "score":
        print(json.dumps(score(Path(root), Path(args[0]))))
    else:
        raise SystemExit("Use fixture, infer or score")
