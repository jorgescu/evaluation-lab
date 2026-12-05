"""Verify marginal mass balance independently of the oracle."""
import json
from pathlib import Path


def grade(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 500:
        return 0
    try:
        r = json.loads(path.read_text())
        if type(r) is not list or len(r) != 4:
            return 0
        if any(type(x) not in (int, float) or not 0 <= x <= 1 for x in r):
            return 0
        accepted = [11, 24, 6, 19]
        return int(all(abs(a + 40*x - p) <= 4e-7
                       for a,x,p in zip(accepted,r,[38,24,6,32])))
    except (OSError, ValueError):
        return 0


if __name__ == "__main__":
    print(grade(Path("/app/mass.json")))
