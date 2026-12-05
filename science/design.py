"""Closed protocols. Changes to the protocol create different experiment IDs."""

import json
import hashlib
from pathlib import Path
import platform
import os
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parent
CODE = ("design.py", "methods.py", "engine.py", "verify.py")
BUDGET = dict(
    cpu_s=30, wall_s=60, memory_mib=1024, artifact_mib=2, slots=1, authorized_eur=0
)
KINDS = [
    "official_result",
    "independent_reproduction",
    "local_education",
    "synthetic_fixture",
    "imported_result",
    "statistical_prediction",
    "unverified_claim",
]


def protocol(
    title,
    question,
    hypothesis,
    method,
    baseline,
    dataset,
    equation,
    criteria,
    limitations,
    revision,
    path,
    knob,
    values,
    primary,
    reference,
):
    return locals()


PROTOCOLS = {
    "decode": protocol(
        "Speculative decoding",
        "Can a biased draft preserve the target marginal?",
        "Accepted and corrected tokens match the target within sampling error.",
        "IID proposals in blocks. Verify a prefix, correct the first rejection or draw a bonus.",
        "Direct target draws, one symbol per call",
        "Four-symbol IID laws, 4096 outputs",
        "p = min(p, q) + (p − q)₊",
        "Largest marginal error ≤ simultaneous Hoeffding radius at α = 0.01.",
        "Logical batches replace neural forward calls. Wall times include Python and tracing. Marginals alone cannot test sequence dependence.",
        "Test a context-dependent target and measure end-to-end time on a real decoder.",
        ["Autoregressive inference", "Rejection sampling", "Probability distributions"],
        "block",
        [4, 1, 2, 8],
        "max_error",
        "https://proceedings.mlr.press/v202/leviathan23a.html",
    ),
    "attention": protocol(
        "Linear attention",
        "What changes when a kernel state replaces the score matrix?",
        "Factorization preserves the positive-kernel output to floating-point tolerance.",
        "Unmasked single head, width 8. φ(x) = 1 + ELU(x). Accumulate KᵀV and column sums after the feature map.",
        "Dense same-kernel reference and scaled dot-product softmax",
        "Gaussian Q, K and V, float64",
        "yᵢ = φ(qᵢ)ᵀ S / (φ(qᵢ)ᵀ z)",
        "Maximum absolute factorization error < 1e-10.",
        "Kernel and softmax are different operators. Array sizes omit QKV, allocator and intermediate buffers.",
        "Measure causal prefixes and vary feature dimension.",
        ["Context aggregation", "Kernel factorization", "Associativity"],
        "context",
        [96, 192, 48, 384],
        "softmax_rmse",
        "https://proceedings.mlr.press/v119/katharopoulos20a.html",
    ),
    "place": protocol(
        "Chip macro placement",
        "Does local search improve a legal layout?",
        "Annealing lowers wire cost below both greedy and random best.",
        "Swap or move one of 12 unit blocks on a 5 × 5 grid. Anneal from the greedy layout, T from 3 to 0.05.",
        "Degree-first greedy and best of equally many uniform random layouts",
        "Connected ring plus seeded nets. Grid cells have unit pitch.",
        "L = Σ₍ᵢ,ⱼ₎ ‖xᵢ − xⱼ‖₁",
        "Strictly lower cost than both baselines with no collision or boundary violation.",
        "Two-pin Manhattan length omits routing, congestion and timing. Annealing also gets a greedy start.",
        "Try unequal block sizes and equal total compute.",
        ["Physical design", "Combinatorial optimization", "Computer architecture"],
        "moves",
        [500, 100, 1000],
        "wirelength",
        "https://doi.org/10.1126/science.220.4598.671",
    ),
    "grok": protocol(
        "Grokking",
        "Does held-out performance rise well after training saturates?",
        "Delayed generalization appears inside the allotted training window.",
        "One-hot pairs → 64 tanh units → 13 logits. Full-batch AdamW, lr 0.02, 600 updates.",
        "Training versus held-out accuracy and zero-decay sweep",
        "Ordered pairs modulo 13. One shuffled split of 84 train and 85 held-out pairs per seed.",
        "y = (a + b) mod 13",
        "Train ≥ 0.98 and held-out < 0.5, then both ≥ 0.9 at least 100 updates later.",
        "Thresholds and 20-step checkpoints define an operational event. Commuted pairs can cross splits. No independent test set.",
        "Repeat with disjoint unordered pairs and longer training.",
        ["Delayed generalization", "Regularization", "Modular arithmetic"],
        "decay",
        [0.1, 0.0, 0.3],
        "held_accuracy",
        "https://arxiv.org/abs/2201.02177",
    ),
    "patch": protocol(
        "Activation interventions",
        "Does restoring a selected feature recover a decision?",
        "Patching one training-selected unit restores more true-label margin than a control unit.",
        "2 → 12 tanh → 2 logits. AdamW, lr 0.02, 100 steps. Flip x₀. Restore one clean activation or ablate it on clean input.",
        "Clean, corrupted, lowest-salience patch and all-unit restoration",
        "Gaussian features. Label sign of x₀ + 0.3 x₁. Independent 256 train and 128 held-out rows.",
        "m = (2y − 1)(logit₁ − logit₀)",
        "Selected mean margin gain > control gain and > 0. Full patch recovers clean logits.",
        "Selection uses training interventions only. Causality is local to this network and corruption. An MLP has no attention heads.",
        "Change the corruption and intervene on groups of units.",
        ["Causal intervention", "Activation patching", "Logit margins"],
        "decay",
        [0.01, 0.1, 0.0],
        "margin_gain",
        "https://arxiv.org/abs/2404.15255",
    ),
    "heat": protocol(
        "Neural operators",
        "Can a learned heat map survive a shift in spatial frequency?",
        "The learned map beats persistence on both in-distribution and shifted fields.",
        "Fixed-grid neural map with 64 random tanh features and a ridge-trained readout. Compare with explicit centered finite differences.",
        "Initial field and 100 stable finite-difference steps against the exact sine series",
        "Heat flow on [0,1], zero endpoints, 33 nodes, t = 0.02. Train 192 mixtures of modes 1–3. Test 32 within and 32 on modes 4–6.",
        "uₜ = uₓₓ,   aₖ(t) = aₖ(0) exp(−π²k²t)",
        "Learned RMSE < persistence RMSE in both bands. Inspect finite differences separately.",
        "A discrete function-to-function model on one grid. Small absolute error in a decaying field can mask large relative error.",
        "Vary the grid and compare normalized error across diffusivities.",
        [
            "Partial differential equations",
            "Functional approximation",
            "Numerical methods",
        ],
        "ridge",
        [0.001, 0.1, 0.01],
        "shift_rmse",
        "https://arxiv.org/abs/2010.08895",
    ),
}


def dump(x):
    def convert(a):
        if isinstance(a, (np.ndarray, np.generic)):
            return a.tolist()
        raise TypeError(type(a))

    return json.dumps(
        x, sort_keys=True, allow_nan=False, separators=(",", ":"), default=convert
    ).encode()


def digest(x):
    return hashlib.sha256(x if isinstance(x, bytes) else dump(x)).hexdigest()


def environment():
    return dict(
        python=platform.python_version(),
        numpy=np.__version__,
        system=platform.system(),
        machine=platform.machine(),
        threads=1,
        device="CPU",
        energy_j=None,
    )


def revision():
    ref = os.environ.get("SCIENCE_REVISION")
    if ref is None:
        r = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
        )
        ref = r.stdout.strip() if r.returncode == 0 else "uncommitted"
    return ref


def source():
    return {p: digest((ROOT / p).read_bytes()) for p in CODE}


def inputs(key, seed, value):
    r = np.random.default_rng(seed)
    if key == "decode":
        return dict(p=[0.36, 0.13, 0.29, 0.22], q=[0.13, 0.41, 0.32, 0.14])
    if key == "attention":
        return dict(zip("qkv", r.normal(size=(3, int(value), 8))))
    if key == "place":
        edges = {(i, i + 1) for i in range(11)} | {(0, 11)}
        while len(edges) < 22:
            edges.add(tuple(sorted(r.choice(12, 2, replace=False))))
        return dict(edges=sorted(edges))
    if key == "grok":
        return dict(order=r.permutation(169))
    if key == "patch":
        return dict(x=r.normal(size=(384, 2)))
    if key == "heat":
        return dict(coeff=r.uniform(-1, 1, (256, 3)))
    raise ValueError("Unknown protocol")


def spec(key, seed, value=None, commit=None, env=None):
    p = PROTOCOLS[key]
    if type(seed) != int or not 0 <= seed < 2**32:
        raise ValueError("Invalid seed")
    if value is None:
        value = p["values"][0]
    if type(value) not in (int, float) or value not in p["values"]:
        raise ValueError("Unsupported setting")
    value = p["values"][p["values"].index(value)]
    d = dict(
        version=1,
        kind="local_education",
        algorithm=key,
        seed=seed,
        parameter={p["knob"]: value},
        protocol=p,
        budget=BUDGET,
        commit=revision() if commit is None else commit,
        environment=environment() if env is None else env,
        code=source(),
        dataset_sha256=digest(inputs(key, seed, value)),
    )
    return dict(d, id=digest(d)[:24])


def validate(d, strict=True):
    import re

    if not re.fullmatch("uncommitted|[0-9a-f]{40}", d["commit"]):
        raise ValueError("Invalid revision")
    k = d["algorithm"]
    v = d["parameter"][PROTOCOLS[k]["knob"]]
    expected = spec(k, d["seed"], v, d["commit"], None if strict else d["environment"])
    if dump(expected) != dump(d):
        raise ValueError("Manifest, code, dataset or environment mismatch")
    return k, d["seed"], v
