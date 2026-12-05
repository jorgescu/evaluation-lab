"""Only the reviewed educational task can be launched. No external agents."""

import json
import os
import hashlib
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tomllib
import sys

ROOT = Path(__file__).resolve().parent
VERSION = "0.25.0"


def doctor():
    try:
        installed = version("harbor")
    except PackageNotFoundError:
        installed = None
    return dict(
        installed=installed,
        required=VERSION,
        compatible=installed == VERSION,
        docker_cli=bool(shutil.which("docker")),
        tasks=[p.parent.name for p in (ROOT / "educational").glob("*/task.toml")],
    )


def config(task, jobs):
    data = tomllib.loads((task / "task.toml").read_text())
    if data["verifier"]["environment_mode"] != "separate":
        raise ValueError("Verifier must be independent")
    for e in [data["environment"], data["verifier"]["environment"]]:
        if [
            e[k] for k in ("gpus", "cpus", "memory_mb", "storage_mb", "network_mode")
        ] != [0, 1, 512, 2048, "no-network"]:
            raise ValueError("Outside local policy")
    return dict(
        tasks=[dict(path=str(task))],
        jobs_dir=str(jobs),
        agents=[dict(name="oracle"), dict(name="nop")],
        environment=dict(type="docker"),
        n_concurrent_trials=1,
        retry=dict(max_retries=0),
    )


def ingest(path):
    obj = json.loads(path.read_bytes())
    exc = obj.get("exception_info")
    if exc:
        kind = str(exc.get("exception_type", ""))
        return {"status": "timeout" if "Timeout" in kind else "execution failure"}
    agent = obj["agent_info"]["name"]
    if (
        agent not in ("oracle", "nop")
        or obj.get("verifier_environment_mode") != "separate"
    ):
        raise ValueError("Unexpected agent or verifier")
    reward = float((path.parent / "verifier" / "reward.txt").read_text())
    if reward != obj["verifier_result"]["rewards"]["reward"] or reward not in (0, 1):
        raise ValueError("Inconsistent reward")
    trace = {}
    for k in ("environment_setup", "agent_execution", "verifier"):
        phase = obj.get(k) or {}
        trace[k] = [phase.get(field) for field in ("started_at", "finished_at")]
    return dict(
        agent=agent,
        reward=reward,
        trace=trace,
        mode="separate",
        task_checksum=obj["task_checksum"],
        result_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        artifact_sha256=[
            hashlib.sha256(f.read_bytes()).hexdigest()
            for f in path.parent.rglob("mass.json")
            if f.is_file() and not f.is_symlink() and f.stat().st_size <= 500
        ],
    )


def run():
    d = doctor()
    if not (d["compatible"] and d["docker_cli"]):
        raise SystemExit(d)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        env = dict(
            HOME=tmp,
            PATH=os.environ["PATH"],
            LANG="C.UTF-8",
            DOCKER_HOST="unix:///var/run/docker.sock",
        )

        def call(*args):
            return subprocess.check_output(
                args, cwd=tmp, env=env, text=True, timeout=150
            ).strip()

        if (
            int(call("docker", "info", "--format", "{{.MemTotal}}")) < 512 * 1024**2
            or shutil.disk_usage(tmp).free < 2**31
        ):
            raise ValueError("Insufficient local capacity")
        task = base / "residual"
        shutil.copytree(
            ROOT / "educational" / "residual",
            task,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        job = config(task, base / "jobs")
        image = (task / "environment" / "Dockerfile").read_text().splitlines()[0][5:]
        call("docker", "pull", image)
        digest = call(
            "docker", "inspect", "--format", "{{index .RepoDigests 0}}", image
        )
        if not re.fullmatch(
            r"(?:docker.io/library/)?python@sha256:[0-9a-f]{64}", digest
        ):
            raise ValueError("Unexpected base image digest")
        print("IMAGE", digest, flush=True)
        for file in task.rglob("Dockerfile"):
            file.write_text(file.read_text().replace(image, digest))
        (base / "job.json").write_text(json.dumps(job))
        subprocess.run(
            ["harbor", "run", "-c", "job.json"],
            env=env,
            cwd=tmp,
            timeout=420,
            check=True,
        )
        trials = [ingest(p) for p in sorted((base / "jobs").glob("*/*/result.json"))]
        print(
            "HARBOR_EVIDENCE",
            json.dumps(dict(version=VERSION, image=digest, trials=trials)),
        )
        if len(trials) != 2 or {t.get("agent"): t.get("reward") for t in trials} != {
            "oracle": 1,
            "nop": 0,
        }:
            raise SystemExit("Educational control failed")


if __name__ == "__main__":
    if sys.argv[1:] == ["run"]:
        run()
    elif sys.argv[1:] == ["doctor"]:
        print(json.dumps(doctor()))
    else:
        raise SystemExit("Use doctor or run")
