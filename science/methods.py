"""Small, from-scratch NumPy experiments on generated inputs only."""

from time import perf_counter
import math
import numpy as np
from design import inputs, validate, digest


def timed(fn):
    fn()
    durations = []
    for _ in range(5):
        start = perf_counter()
        value = fn()
        durations.append(perf_counter() - start)
    return value, float(np.median(durations))


def rmse(x, y):
    return float(np.sqrt(np.mean(np.square(x - y))))


def decode(data, r, block, m):
    p, q = map(np.array, (data["p"], data["q"]))
    residual = np.maximum(0, p - q)
    residual /= residual.sum()
    n = 4096
    tokens = []
    trace = []
    batches = accepted = attempts = drafted = 0
    start = perf_counter()
    while len(tokens) < n:
        proposal = r.choice(4, size=min(block, n - len(tokens)), p=q)
        drafted += len(proposal)
        events = []
        batches += 1
        for i in proposal:
            attempts += 1
            u = r.random()
            threshold = min(1, p[i] / q[i])
            ok = u < threshold
            out = i if ok else r.choice(4, p=residual)
            accepted += int(ok)
            tokens.append(out)
            events.append([i, u, threshold, bool(ok), out])
            if not ok:
                break
        bonus = None
        if ok and len(tokens) < n:
            bonus = r.choice(4, p=p)
            tokens.append(bonus)
        if len(trace) < 48:
            trace.append(dict(proposal=proposal, events=events, bonus=bonus))
    elapsed = perf_counter() - start
    start = perf_counter()
    direct = [r.choice(4, p=p) for _ in range(n)]
    base = perf_counter() - start
    obs = np.bincount(tokens, minlength=4) / n
    radius = math.sqrt(math.log(2 * len(p) / 0.01) / (2 * n))
    m("max_error", max(abs(obs - p)), "probability", "min", n)
    m(
        "direct_error",
        max(abs(np.bincount(direct, minlength=4) / n - p)),
        "probability",
        "min",
        n,
    )
    m(
        "coverage_radius",
        radius,
        "probability",
        n=n,
        uncertainty="99% simultaneous IID bound",
    )
    m("accepted_fraction", accepted / attempts, "fraction", "max", attempts)
    m("target_batches", batches, "logical calls", "min")
    m("baseline_calls", n, "logical calls")
    m("draft_symbols", drafted, "symbols")
    m("elapsed", elapsed, "s", "min")
    m("direct_elapsed", base, "s", "min")
    m("throughput", n / elapsed, "symbols/s", "max")
    return dict(
        p=p,
        q=q,
        observed=obs,
        correction=residual,
        batches=trace,
        output_hash=digest(tokens),
    )


def attention(data, r, n, m):
    q, k, v = [data[x] for x in "qkv"]

    def phi(x):
        return np.exp(np.minimum(x, 0)) + np.maximum(x, 0)

    def standard():
        a = q @ k.T / np.sqrt(q.shape[1])
        a = np.exp(a - a.max(axis=1, keepdims=True))
        a /= a.sum(axis=1, keepdims=True)
        return a @ v, a

    def linear():
        x, y = phi(q), phi(k)
        state = y.T @ v
        z = y.sum(axis=0)
        return x @ state / (x @ z)[:, None], state, z

    (y, a), t = timed(standard)
    (b, s, z), u = timed(linear)
    c = phi(q) @ phi(k).T
    c /= c.sum(axis=1, keepdims=True)
    m("softmax_rmse", rmse(y, b), "output", "min", n)
    m("kernel_error", abs(c @ v - b).max(), "output", "min", n)
    m("dense_scores", a.nbytes, "bytes")
    m("kernel_state", s.nbytes + z.nbytes, "bytes")
    m("softmax_median", t, "s", "min", 5)
    m("linear_median", u, "s", "min", 5)
    return dict(
        q=q[:12],
        k=k[:12],
        v=v[:12],
        soft=a[:12, :12],
        kernel=c[:12, :12],
        state=s,
        normalizer=z,
        row_rmse=np.sqrt(np.mean((y - b) ** 2, axis=1)),
    )


def distance(a, b):
    return abs(a % 5 - b % 5) + abs(a // 5 - b // 5)


def place(data, r, moves, m):
    edges = [(int(a), int(b)) for a, b in data["edges"]]
    nodes = {i: set() for i in range(12)}
    for a, b in edges:
        nodes[a].add(b)
        nodes[b].add(a)

    def cost(p):
        return sum(distance(p[i], p[j]) for i, j in edges)

    pos = {}
    for i in sorted(nodes, key=lambda x: -len(nodes[x])):
        pos[i] = min(
            set(range(25)) - set(pos.values()),
            key=lambda c: (
                sum(distance(c, pos[j]) for j in nodes[i] if j in pos),
                distance(12, c),
                c,
            ),
        )
    greedy = [pos[i] for i in range(12)]
    random_best = min(
        (r.choice(25, 12, replace=False).tolist() for _ in range(moves)), key=cost
    )
    current = best = greedy
    curve = [[0, cost(current), cost(best), best, current]]
    for step in range(1, moves + 1):
        i = int(r.integers(12))
        dest = int(r.integers(25))
        nxt = current.copy()
        if dest in current:
            nxt[current.index(dest)] = current[i]
        nxt[i] = dest
        T = 3 * (0.05 / 3) ** (step / moves)
        if cost(nxt) <= cost(current) or r.random() < math.exp(
            (cost(current) - cost(nxt)) / T
        ):
            current = nxt
        if cost(current) < cost(best):
            best = current
        if step % 10 == 0:
            curve.append([step, cost(current), cost(best), best, current])
    for name, layout in [
        ("greedy", greedy),
        ("random_best", random_best),
        ("wirelength", best),
    ]:
        m(name, cost(layout), "grid pitches", "min")
    m("overlap", len(best) - len(set(best)), "cells", "min")
    m("outside", sum(x < 0 or x >= 25 for x in best), "blocks", "min")
    return dict(edges=edges, greedy=greedy, random=random_best, curve=curve)


def net(r, d, h, c):
    return [
        r.normal(0, 1 / np.sqrt(d), (d, h)),
        np.zeros(h),
        r.normal(0, 1 / np.sqrt(h), (h, c)),
        np.zeros(c),
    ]


def forward(w, x):
    a = np.tanh(x @ w[0] + w[1])
    return a, a @ w[2] + w[3]


def stats(o, y):
    return (
        float(np.mean(np.logaddexp.reduce(o, axis=1) - o[np.arange(len(y)), y])),
        float(np.mean(o.argmax(axis=1) == y)),
    )


def train(w, x, y, n, steps, decay):
    first = [np.zeros_like(b) for b in w]
    second = [np.zeros_like(b) for b in w]
    initial = forward(w, x[:n])[0]
    curve = []
    for t in range(steps + 1):
        a, o = forward(w, x[:n])
        if t % 20 == 0:
            held = forward(w, x[n:])[1]
            curve.append(
                [
                    t,
                    *stats(o, y[:n]),
                    *stats(held, y[n:]),
                    np.sqrt(sum((b * b).sum() for b in w)),
                    rmse(a, initial),
                ]
            )
        if t == steps:
            break
        g = np.exp(o - o.max(axis=1, keepdims=True))
        g /= g.sum(axis=1, keepdims=True)
        g[np.arange(n), y[:n]] -= 1
        g /= n
        da = (g @ w[2].T) * (1 - a * a)
        for i, grad in enumerate([x[:n].T @ da, da.sum(0), a.T @ g, g.sum(0)]):
            first[i] = 0.9 * first[i] + 0.1 * grad
            second[i] = 0.999 * second[i] + 0.001 * grad**2
            u = first[i] / (1 - 0.9 ** (t + 1))
            v = second[i] / (1 - 0.999 ** (t + 1))
            w[i] -= 0.02 * (u / (np.sqrt(v) + 1e-8) + decay * w[i])
    return curve


def grok(data, r, decay, m):
    order = data["order"]
    a, b = order // 13, order % 13
    x = np.hstack([np.eye(13)[a], np.eye(13)[b]])
    y = (a + b) % 13
    w = net(r, 26, 64, 13)
    curve = train(w, x, y, 84, 600, decay)
    row = curve[-1]
    delay = any(
        u[2] >= 0.98
        and u[4] < 0.5
        and any(v[0] >= u[0] + 100 and min(v[2], v[4]) >= 0.9 for v in curve)
        for u in curve
    )
    m("held_accuracy", row[4], "fraction", "max", 85)
    m("train_accuracy", row[2], "fraction", "max", 84)
    m("accuracy_gap", row[2] - row[4], "fraction")
    m("delayed_event", int(delay), "indicator")
    return dict(curve=curve, split=order, activation=forward(w, x[84:90])[0][:, :16])


def patch(data, r, decay, m):
    x = data["x"]
    y = (x[:, 0] + 0.3 * x[:, 1] > 0).astype(int)
    w = net(r, 2, 12, 2)
    curve = train(w, x, y, 256, 100, decay)
    a, clean = forward(w, x)
    b, corrupt = forward(w, x * [-1, 1])
    impact = (a - b) * (w[2][:, 1] - w[2][:, 0]) * (2 * y - 1)[:, None]
    salience = impact[:256].mean(axis=0)
    j, k = int(salience.argmax()), int(salience.argmin())

    def intervene(src, indices, restore=True):
        c = src.copy()
        c[:, indices] = a[:, indices] if restore else 0
        return c @ w[2] + w[3]

    conditions = dict(
        clean=clean,
        corrupted=corrupt,
        selected=intervene(b, j),
        control=intervene(b, k),
        ablated=intervene(a, j, False),
        full=intervene(b, slice(None)),
    )
    for name, o in conditions.items():
        m(name + "_accuracy", stats(o[256:], y[256:])[1], "fraction", "max", 128)
    m("full_error", abs(conditions["full"] - clean).max(), "logits", "min", 128)
    m("margin_gain", impact[256:, j].mean(), "logits", "max", 128)
    m("control_gain", impact[256:, k].mean(), "logits", "max", 128)
    m(
        "ablation_change",
        ((2 * y - 1) * (-a[:, j]) * (w[2][j, 1] - w[2][j, 0]))[256:].mean(),
        "logits",
        n=128,
    )
    return dict(
        curve=curve,
        clean=a[256:268],
        corrupt=b[256:268],
        salience=salience,
        effects=impact[256:].mean(axis=0),
        selected=j,
        control=k,
        examples={k: v[256:268] for k, v in conditions.items()},
    )


def heat(data, r, ridge, m):
    x = np.linspace(0, 1, 33)
    modes = np.arange(1, 7)
    basis = np.sin(np.pi * modes[:, None] * x)
    basis[:, [0, -1]] = 0
    c = np.zeros((256, 6))
    c[:224, :3] = data["coeff"][:224]
    c[224:, 3:] = data["coeff"][224:]
    u = c @ basis
    exact = (c * np.exp(-(np.pi**2) * modes**2 * 0.02)) @ basis
    w = r.normal(0, 0.10, (33, 64))
    start = perf_counter()
    features = np.tanh(u[:192] @ w)
    weights = np.linalg.solve(
        features.T @ features + ridge * np.eye(64), features.T @ exact[:192]
    )
    m("fit_time", perf_counter() - start, "s", "min")
    pred, pt = timed(lambda: np.tanh(u[192:] @ w) @ weights)

    def solver():
        s = u[192:].copy()
        for _ in range(100):
            s[:, 1:-1] += 0.2048 * (s[:, 2:] - 2 * s[:, 1:-1] + s[:, :-2])
        return s

    fd, ft = timed(solver)
    m("inference_median", pt, "s", "min", 5)
    m("solver_median", ft, "s", "min", 5)
    out = {}
    for i, key in ((0, "within"), (32, "shift")):
        sl = slice(i, i + 32)
        target = exact[192:][sl]
        for label, method in [
            ("_rmse", pred),
            ("_classical", fd),
            ("_persistence", u[192:]),
        ]:
            m(key + label, rmse(method[sl], target), "field units", "min", 32)
        m(
            key + "_relative",
            np.linalg.norm(pred[sl] - target) / np.linalg.norm(target),
            "ratio",
            "min",
            32,
        )
        out[key] = dict(
            initial=u[192 + i],
            learned=pred[i],
            classical=fd[i],
            exact=target[0],
            error=pred[i] - target[0],
        )
    return out


METHODS = dict(
    decode=decode, attention=attention, place=place, grok=grok, patch=patch, heat=heat
)


def experiment(spec):
    key, seed, value = validate(spec)
    metrics = {}

    def measure(name, x, unit, direction="observe", n=1, uncertainty=None):
        metrics[name] = dict(
            name=name,
            value=float(x),
            unit=unit,
            direction=direction,
            n=n,
            source="methods.py#" + key,
            conditions=spec["id"],
            uncertainty=uncertainty,
        )

    r = np.random.default_rng(np.random.SeedSequence([seed, 1]))
    state = METHODS[key](inputs(key, seed, value), r, value, measure)
    return dict(metrics=metrics, state=state)
