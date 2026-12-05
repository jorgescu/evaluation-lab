import argparse
from pathlib import Path
import sys
import yaml
from .contracts import Scenario
from .report import write_run


def main() -> int:
    cli = argparse.ArgumentParser(prog="eval-lab")
    sub = cli.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run")
    run.add_argument("scenario", type=Path)
    run.add_argument("--out", type=Path, default=Path("runs"))
    args = cli.parse_args()
    try:
        out = write_run(args.out, Scenario.load(args.scenario))
        print(out.resolve())
        return 0
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
