"""Versioned configuration, audit records and portable dataset fingerprints."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any
from numpy.typing import NDArray
import yaml

Array = NDArray[Any]
Json = dict[str, Any]


def canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=True
    ).encode()


def fingerprint(value: Any) -> str:
    return sha256(canonical(value)).hexdigest()


def ids_hash(ids: Array) -> str:
    return fingerprint(sorted(map(int, ids)))


@dataclass(frozen=True)
class Scenario:
    schema: int
    name: str
    seed: int
    units: int
    weeks: int
    audit_weeks: int
    shift_week: int
    event_intercept: float
    bootstrap: int
    fp_cost: float = 1.0
    fn_cost: float = 4.0

    # Optional config keys; older schema-1 files keep the declared default costs.
    OPTIONAL_KEYS = frozenset({"fp_cost", "fn_cost"})

    def __post_init__(self) -> None:
        for key in (
            "schema",
            "seed",
            "units",
            "weeks",
            "audit_weeks",
            "shift_week",
            "bootstrap",
        ):
            if type(getattr(self, key)) is not int:
                raise ValueError(f"{key} must be an integer")
        if (
            self.schema != 1
            or not isinstance(self.name, str)
            or not re.fullmatch(r"[a-z][a-z0-9-]{0,40}", self.name)
        ):
            raise ValueError("Invalid scenario version or name")
        if not (
            0 <= self.seed < 2**31
            and 20 <= self.units <= 300
            and 20 <= self.weeks <= 80
            and 2 <= self.audit_weeks <= self.weeks // 3
        ):
            raise ValueError("Scenario dimensions outside supported bounds")
        if not 1 <= self.shift_week < self.weeks or not 20 <= self.bootstrap <= 500:
            raise ValueError("Invalid shift week or bootstrap count")
        if (
            type(self.event_intercept) not in (int, float)
            or not -8 <= self.event_intercept <= 0
        ):
            raise ValueError("Invalid event intercept")
        for key in ("fp_cost", "fn_cost"):
            value = getattr(self, key)
            if type(value) not in (int, float) or not 0.1 <= value <= 100:
                raise ValueError(f"{key} must be a finite cost in [0.1, 100]")

    @classmethod
    def load(cls, path: Path) -> Scenario:
        if path.stat().st_size > 4096:
            raise ValueError("Configuration exceeds 4096 bytes")
        raw = path.read_text()
        tree = yaml.compose(raw, Loader=yaml.SafeLoader)
        if not isinstance(tree, yaml.MappingNode):
            raise ValueError("Expected a mapping")
        keys = [str(k.value) for k, _ in tree.value]
        names = {f.name for f in fields(cls)}
        required = names - cls.OPTIONAL_KEYS
        if (
            len(set(keys)) != len(keys)
            or not required <= set(keys) <= names
        ):
            raise ValueError("Missing, duplicate or unrecognized config field")
        return cls(**yaml.safe_load(raw))

    def export(self) -> Json:
        return asdict(self)


@dataclass(frozen=True)
class Panel:
    X: Array
    y: Array
    unit: Array
    day: Array
    label_day: Array
    available_day: dict[str, Array]
    digest: str

    def __len__(self) -> int:
        return len(self.y)


@dataclass(frozen=True)
class Split:
    name: str
    train: Array
    calibration: Array
    test: Array
    audit: Array

    def roles(self) -> dict[str, Array]:
        return {r: getattr(self, r) for r in ("train", "calibration", "test", "audit")}


FEATURES = ("temperature", "duty", "season_sin", "season_cos", "unit_code")
COLUMNS = {name: i + 1 for i, name in enumerate((*FEATURES, "event_receipt"))}
