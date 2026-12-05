"""Build a traversable graph. Curriculum links are explicitly editorial."""

from design import PROTOCOLS, digest


# Explanations concern only the implementation in this repository.
MECHANISMS = {
    "decode": (
        "IID categorical sampler",
        "The unconditional accepted mass for symbol i is min(pᵢ,qᵢ). The missing mass is positive only where the target exceeds the proposal. Normalizing that deficit defines the correction law. A verified block ends at the first rejection.",
    ),
    "attention": (
        "Single unmasked attention head",
        "For a dot product of positive features, summing φ(k)vᵀ once yields S. A second vector z sums φ(k). Multiplying each query into these two objects yields a normalized output without storing the N × N weights. Softmax uses a different kernel.",
    ),
    "place": (
        "Discrete layout and two-pin netlist",
        "The cost adds horizontal and vertical separation along every edge. Moving to an occupied cell swaps its blocks. Uphill steps are accepted with probability exp(−ΔL/T), so the current cost may rise while the best cost cannot.",
    ),
    "grok": (
        "26 → 64 → 13 tanh network",
        "Each of two one-hot vectors identifies a residue. Training minimizes cross-entropy on a subset of ordered pairs. Fitting each observed combination need not recover the modular rule. The held-out curve tests that distinction.",
    ),
    "patch": (
        "2 → 12 → 2 tanh network",
        "The final layer is linear in its hidden units. Replacing one activation therefore changes the true-label logit margin by the activation difference times the signed class-weight difference. Restoring all activations must recover the clean logits.",
    ),
    "heat": (
        "Random tanh features with a ridge readout",
        "Sine modes vanish at both ends of the interval. Each second derivative multiplies its mode by −π²k², giving exponential decay. Higher modes leave a small target norm. Dividing by that norm exposes error hidden by a persistence baseline.",
    ),
}


def landscape(registry, runs):
    nodes = {}
    edges = set()

    def add(kind, label, level, route="", detail="", ref=None):
        tag = kind + "-" + digest(ref or label)[:16]
        if tag not in nodes:
            nodes[tag] = dict(
                id=tag, type=kind, label=label, level=level, route=route, detail=detail
            )
        return tag

    def link(a, rel, b, source="Editorial interpretation"):
        if a != b:
            edges.add((a, rel, b, source))

    root = add("Benchmark", "FantasticML", 0, detail=registry["pin"])
    for t in registry["tasks"]:
        domain = add("ResearchDomain", t["domain"], 1)
        task = add("BenchmarkTask", t["title"], 2, t["id"], t["motivation"])
        q = add("ResearchProblem", t["question"], 2, t["id"])
        concept = add("Concept", t["concept"], 3)
        gpu = add("ComputationalResource", t["hardware"], 2)
        link(root, "contains", domain, registry["taxonomy"])
        link(domain, "contains", task, registry["taxonomy"])
        link(task, "requires", gpu, registry["source"] + "/README.md")
        link(task, "evaluates", q)
        link(q, "related_to", concept)
        if t["related"]:
            k = t["related"]
            p = PROTOCOLS[k]
            link(task, "related_to", add("Method", p["title"], 3, k, p["method"]))
    paths = {}
    for k, p in PROTOCOLS.items():
        alg = add("Method", p["title"], 3, k, p["method"])
        path = [alg] + [add("Concept", name, 3) for name in p["path"]]
        arch, mechanism = MECHANISMS[k]
        eq = add("MathematicalObject", p["equation"], 4, k, mechanism)
        link(
            alg,
            "depends_on",
            add("Architecture", arch, 3, k, p["method"]),
            "methods.py",
        )
        for a, b in zip(path, path[1:]):
            link(a, "study_next", b)
        link(path[-1], "related_to", eq)
        link(alg, "requires", eq, "design.py")
        link(alg, "inspired_by", add("PaperReference", p["reference"], 4, k))
        link(
            alg,
            "constrained_by",
            add("Constraint", p["limitations"], 4, k),
            "design.py",
        )
        link(alg, "related_to", add("OpenProblem", p["revision"], 4, k))
        hypo = add("Hypothesis", p["hypothesis"], 4, k)
        exp = add("ExperimentSpec", p["title"] + " protocol", 5, k, p["criteria"])
        link(exp, "implements", alg, "design.py")
        link(exp, "evaluates", hypo, "design.py")
        link(exp, "implements", eq, "methods.py")
        link(exp, "depends_on", add("Dataset", p["dataset"], 4, k), "design.py")
        paths[k] = path + [eq, exp]
        link(exp, "measures", add("Metric", p["primary"], 5, k), "design.py")
    jobs = {}
    for b in runs:
        d = b["experiment"]
        i, k = d["id"], d["algorithm"]
        evidence = add(
            "Evidence", i[:8] + " · " + b["verification"]["finding"], 6, i, ref=i
        )
        artifact = add("Artifact", i + ".zip", 6, i, b["sha256"])
        hyp = add("Hypothesis", d["protocol"]["hypothesis"], 4, k)
        job = add(
            "ExperimentRun",
            k
            + " · seed "
            + str(d["seed"])
            + " · "
            + str(next(iter(d["parameter"].values()))),
            5,
            i,
            ref=i,
        )
        jobs[i] = job
        link(job, "implements", paths[k][-1], i)
        link(job, "produces", evidence, i)
        link(evidence, "depends_on", artifact, i)
        link(
            evidence,
            "supports" if b["verification"]["criterion_met"] else "challenges",
            hyp,
            i,
        )
        statement = b["verification"]["finding"] + " · " + d["protocol"]["criteria"]
        link(evidence, "supports", add("ScientificClaim", statement, 6, i, ref=i), i)
        for dep in b["provenance"]["dependencies"]:
            if dep in jobs:
                link(job, "depends_on", jobs[dep], i)
    return dict(root=root, nodes=nodes, edges=sorted(edges), paths=paths)
