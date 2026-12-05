"""One-way export. No consumer commands, solver aliases or simulated agent traces."""

import sys
from pathlib import Path
from design import dump
from engine import read_bundle


def project(b):
    d, v = b["experiment"], b["verification"]
    key = d["algorithm"]
    events = b["log"]
    record = dict(
        version="science-exchange/1",
        id=d["id"],
        kind=d["kind"],
        artifact=b["sha256"],
        claim=b["claim"],
        verification=v,
        commit=d["commit"],
        concept_path=d["protocol"]["path"],
        limitations=d["protocol"]["limitations"],
        workload=dict(
            parents=b["provenance"]["dependencies"],
            clock="UTC",
            capacity=1,
            events=events,
        ),
        resource=dict(
            primary=b["provenance"]["usage"], replay=b["provenance"]["replay"]
        ),
        actions=[
            dict(
                actor=x["role"],
                model=None,
                at=x["time"],
                decision=x["detail"],
                state=x["state"],
            )
            for x in events
        ],
    )
    if key == "heat":
        record["field"] = dict(
            grid=[i / 32 for i in range(33)],
            time=0.02,
            units="dimensionless",
            boundary="zero Dirichlet",
            bands=b["state"],
        )
    if key == "place":
        points = b["state"]["curve"][-1][3]
        record["geometry"] = dict(
            grid=[5, 5],
            units="grid pitch",
            lower_left=[[n % 5, n // 5] for n in points],
            size=[1, 1],
            edges=b["state"]["edges"],
            overlap=b["metrics"]["overlap"]["value"],
        )
    return record


if __name__ == "__main__":
    print(dump(project(read_bundle(Path(sys.argv[1])))).decode())
