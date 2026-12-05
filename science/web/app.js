"use strict";
const $ = (id) => document.getElementById(id),
  token = $("archive").dataset.token;
const repo = "https://github.com/jorgescu/evaluation-lab",
  home = "https://jorgescu.github.io/";
const names = {
  lab: "Research Lab",
  atlas: "ML Frontier Atlas",
  engine: "Discovery Engine",
};
const order = ["decode", "attention", "grok", "patch", "heat", "place"];
const colors = ["#ff659b", "#83d6c5", "#ebb67f", "#b1a3ed", "#eee6da"];
const esc = (x) =>
  String(x)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
const fmt = (x) =>
  x == null
    ? "—"
    : Math.abs(x) > 0 && (Math.abs(x) < 0.001 || Math.abs(x) >= 1e6)
      ? x.toExponential(2)
      : String(+Number(x).toFixed(4));
const pretty = (x) => esc(x.replaceAll("_", " "));
const pre = (x) =>
  `<pre tabindex="0">${esc(typeof x === "string" ? x : JSON.stringify(x, null, 2))}</pre>`;
const det = (title, body, open = false) =>
  `<details ${open ? "open" : ""}><summary>${title}</summary>${body}</details>`;
const option = (v, title, chosen) =>
  `<option value="${esc(v)}" ${chosen ? "selected" : ""}>${esc(title)}</option>`;
const table = (cols, rows, active = -1) =>
  `<div class="scroller" tabindex="0" role="region" aria-label="Scrollable data table"><table><thead><tr>${cols.map((c) => `<th scope="col">${c}</th>`).join("")}</tr></thead><tbody>${rows.map((r, i) => `<tr class="${i === active ? "sel" : ""}">${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
const from64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
async function hash(bytes) {
  return Array.from(
    new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
    (x) => x.toString(16).padStart(2, "0"),
  ).join("");
}
function save(name, bytes) {
  const a = document.createElement("a"),
    url = URL.createObjectURL(
      new Blob([bytes], { type: "application/octet-stream" }),
    );
  a.download = name;
  a.href = url;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
const val = (b) => Object.values(b.experiment.parameter)[0],
  id = (b) => b.experiment.id;
let D,
  P,
  G,
  b,
  k = "heat",
  active,
  version = 0,
  filterText = "",
  domain = "",
  level = "";
const matching = (x) => D.runs.filter((r) => r.experiment.algorithm === x);
const nodeRoute = (type, route) =>
  Object.values(G.nodes).find((n) => n.type === type && n.route === route)?.id;
const taskURL = (t) => "#atlas/" + nodeRoute("BenchmarkTask", t.id);
const methodURL = (key) => "#atlas/" + G.paths[key][0];
const route = (page, part) => "#" + page + (part ? "/" + part : "");
const select = (id, arr, selected, lab) =>
  `<label>${esc(lab)} <select id="${id}">${arr.map(([v, t]) => option(v, t, v === selected)).join("")}</select></label>`;
const mono = (x) => `<span class="mono">${esc(x)}</span>`;
const num = (name, val, unit = "") =>
  `<div><span>${pretty(name)}</span><strong>${esc(val)}</strong><small>${esc(unit)}</small></div>`;
const eq = (p) => `<div class="equation">${esc(p.equation)}</div>`;
const svg = (W, H, title, body) =>
  `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title)}"><title>${esc(title)}</title>${body}</svg>`;

function lines(names, values, cursor, xmax, caption) {
  const W = Math.max(
      310,
      Math.min(
        900,
        $("plot")?.clientWidth / (k === "place" && innerWidth > 600 ? 2 : 1) ||
          650,
      ),
    ),
    H = W < 500 ? 210 : 235;
  const all = values.flat(),
    n = values[0].length;
  let lo = Math.min(...all),
    hi = Math.max(...all);
  if (lo === hi) {
    lo -= 0.5;
    hi += 0.5;
  }
  const X = (i) => 58 + ((W - 83) * i) / (n - 1),
    Y = (z) => 18 + ((H - 49) * (hi - z)) / (hi - lo);
  let buf = "";
  for (let j = 0; j <= 4; j++) {
    let z = lo + ((hi - lo) * j) / 4,
      y = Y(z),
      x = X((j * (n - 1)) / 4);
    buf += `<path d="M58 ${y}H${W - 25} M${x} 18V${H - 31}" stroke="#323136" fill="none"/><text x="51" y="${y + 4}" text-anchor="end">${+z.toPrecision(2)}</text><text x="${x}" y="${H - 8}" text-anchor="middle">${fmt((xmax * j) / 4)}</text>`;
  }
  const style = ["", "7 3", "2 4", "12 3 2 3", "1 4"];
  values.forEach((a, j) => {
    buf += `<polyline fill="none" stroke="${colors[j]}" stroke-width="${j ? 2 : 3}" stroke-dasharray="${style[j]}" points="${a.map((z, i) => X(i) + "," + Y(z)).join(" ")}"/>`;
  });
  buf += `<path stroke="#a19ca2" stroke-dasharray="3 3" d="M${X(cursor)} 7V${H - 24}"/>`;
  values.forEach(
    (a, j) =>
      (buf += `<circle cx="${X(cursor)}" cy="${Y(a[cursor])}" r="4.5" stroke="#111" fill="${colors[j]}"/>`),
  );
  return `<div class="legend">${names.map((name, j) => `<span><i style="border-top:2px ${["solid", "dashed", "dotted", "dashed"][j]} ${colors[j]}"></i>${name} <b>${fmt(values[j][cursor])}</b></span>`).join("")}</div><div id="lines">${svg(W, H, caption, buf)}</div><small>${caption}</small>`;
}
function grid(a, title, cursor, scale = null) {
  const h = a.length,
    w = a[0].length,
    max = scale || Math.max(...a.flat().map(Math.abs)) || 1;
  let parts = a
    .map((row, y) =>
      row
        .map(
          (v, x) =>
            `<rect x="${x * 18 + 2}" y="${y * 18 + 2}" width="16" height="16" fill="${v < 0 ? colors[1] : colors[0]}" opacity="${0.08 + (0.92 * Math.abs(v)) / max}"><title>${y}, ${x} · ${fmt(v)}</title></rect>`,
        )
        .join(""),
    )
    .join("");
  parts += `<rect x="1" y="${cursor * 18 + 1}" width="${18 * w}" height="18" fill="none" stroke="#fff"/>`;
  return `<div><div class="legend">${title} · max |x| ${fmt(max)}</div>${svg(w * 18 + 3, h * 18 + 3, title, parts)}<p class="mono">${a[cursor].map(fmt).join(" · ")}</p></div>`;
}
function layout(cells, edges) {
  const x = (i) => ((cells[i] % 5) + 0.5) * 52,
    y = (i) => (Math.floor(cells[i] / 5) + 0.5) * 52;
  let draw = "";
  for (let n = 0; n <= 5; n++)
    draw += `<path stroke="#38383d" d="M${52 * n} 0V260 M0 ${52 * n}H260"/>`;
  for (let [i, j] of edges)
    draw += `<path stroke="${colors[1]}" stroke-opacity=".68" d="M${x(i)} ${y(i)} L${x(j)} ${y(j)}"/>`;
  cells.forEach(
    (_, i) =>
      (draw += `<rect x="${x(i) - 16}" y="${y(i) - 16}" width="32" height="32" rx="4" fill="#4e2034" stroke="#ff659b"/><text x="${x(i)}" y="${y(i) + 4}" text-anchor="middle" style="fill:#eee">${i}</text>`),
  );
  return svg(260, 260, "Unit cells and two-pin nets", draw);
}
const figures = {
  heat: [
    "Heat flow at t = 0.02",
    [
      "Shifted · modes 4–6",
      "Within · modes 1–3",
      "Shifted · signed error",
      "Within · signed error",
      "Shifted · initial condition",
      "Within · initial condition",
    ],
    "Grid node",
  ],
  place: [
    "Search on a 5 × 5 grid",
    ["Incumbent", "Current layout", "Greedy", "Random best"],
    "Checkpoint",
  ],
  decode: ["Verification of a draft block", ["Proposal trace"], "Block"],
  attention: [
    "Context and state",
    [
      "Softmax / positive kernel",
      "Queries / keys",
      "Values",
      "Accumulated state",
    ],
    "Row",
  ],
  grok: [
    "Generalization during training",
    [
      "Accuracy",
      "Cross-entropy",
      "Weight norm",
      "Hidden drift",
      "Final activations",
    ],
    "Index",
  ],
  patch: [
    "Intervention on held-out inputs",
    ["Clean / corrupted activations", "Unit effects", "Logits by intervention"],
    "Index",
  ],
};
function setupPlot() {
  const [title, modes, label] = figures[k];
  $("figure").innerHTML =
    `<div class="row"><figcaption><span>FIG. 0${order.indexOf(k) + 1}</span>${title}</figcaption>${select(
      "mode",
      modes.map((s, i) => [i, s]),
      0,
      "View",
    )}</div><div id="plot"></div><label class="opts">${label}<input type="range" min="0" id="cursor"><output id="step"></output></label><div class="callout" id="caption"></div>`;
  const s = b.state;
  function mode() {
    const z = +$("mode").value;
    const n =
      k === "heat"
        ? 33
        : k === "decode"
          ? s.batches.length
          : k === "attention"
            ? z === 3
              ? 8
              : 12
            : k === "patch"
              ? 12
              : k === "grok" && z === 4
                ? 6
                : s.curve.length;
    $("cursor").max = n - 1;
    $("cursor").value =
      k === "heat" ? 10 : k === "place" || k === "grok" ? n - 1 : 0;
    drawPlot();
  }
  $("mode").onchange = mode;
  $("cursor").oninput = drawPlot;
  mode();
}
function drawPlot() {
  const s = b.state,
    m = b.metrics,
    z = +$("mode").value,
    t = +$("cursor").value;
  const pair = (a, c) => `<div class="plotpair">${a}${c}</div>`;
  let body = "",
    caption = "",
    facts;
  const cols = (indices) => indices.map((j) => s.curve.map((row) => row[j]));
  if (k === "heat") {
    const band = z % 2 ? "within" : "shift",
      a = s[band];
    const keys =
      z >= 4
        ? ["initial", "exact"]
        : z >= 2
          ? ["error"]
          : ["learned", "exact", "classical"];
    body = lines(
      keys,
      keys.map((u) => a[u]),
      t,
      1,
      "Position x · field units · first held-out mixture in this band",
    );
    caption = `At x = ${fmt(t / 32)}, the learned value differs from the exact solution by ${fmt(a.error[t])}. The following errors use all 32 held-out fields in this band.`;
    facts = ["rmse", "classical", "relative"].map((n) => band + "_" + n);
  } else if (k === "place") {
    const row = s.curve[t],
      l = [row[3], row[4], s.greedy, s.random][z];
    body = pair(
      layout(l, s.edges),
      "<div>" +
        lines(
          ["current", "best"],
          cols([1, 2]),
          t,
          val(b),
          "Annealing moves · cost in grid pitches",
        ) +
        "</div>",
    );
    const length = s.edges.reduce(
      (a, [i, j]) =>
        a +
        Math.abs((l[i] % 5) - (l[j] % 5)) +
        Math.abs(Math.floor(l[i] / 5) - Math.floor(l[j] / 5)),
      0,
    );
    caption = `Move ${row[0]} · Displayed layout costs ${length} pitches. Lines identify connections. Length is measured along the grid. Final costs below.`;
    facts = ["wirelength", "greedy", "random_best"];
  } else if (k === "decode") {
    const batch = s.batches[t];
    body = table(
      ["Symbol", "Target p", "Draft q", "Correction", "Observed"],
      s.p.map((p, j) => [
        j,
        fmt(p),
        fmt(s.q[j]),
        fmt(s.correction[j]),
        fmt(s.observed[j]),
      ]),
    );
    body += table(
      ["Proposed", "Draw u", "Accept if u <", "Outcome", "Output"],
      batch.proposal.map((x, j) => {
        const e = batch.events[j];
        return e
          ? [
              x,
              fmt(e[1]),
              fmt(e[2]),
              e[3]
                ? '<span class="curt">Accepted</span>'
                : '<span class="signal">Corrected</span>',
              e[4],
            ]
          : [x, "—", "—", "Discarded", "—"];
      }),
    );
    caption = `First ${s.batches.length} blocks retained · Bonus symbol ${batch.bonus ?? "—"}. Marginal error ${fmt(m.max_error.value)} versus a 99% simultaneous radius of ${fmt(m.coverage_radius.value)}.`;
    facts = ["accepted_fraction", "target_batches", "elapsed"];
  } else if (k === "attention") {
    const keys = [["soft", "kernel"], ["q", "k"], ["v"], ["state"]][z],
      mx = Math.max(...keys.flatMap((x) => s[x].flat().map(Math.abs)));
    const gs = keys.map((x) => grid(s[x], x, t, mx));
    body = gs.length === 2 ? pair(...gs) : gs[0];
    caption = `Row ${t} · Pink positive, mint negative. ${z === 3 ? "Full 8 × 8 kernel state." : "First 12 positions. Normalization uses the full context."} ${z === 0 ? "Output RMSE for this row is " + fmt(s.row_rmse[t]) + "." : ""}`;
    facts = ["softmax_rmse", "kernel_error", "kernel_state"];
  } else if (k === "grok") {
    const idx = [[2, 4], [1, 3], [5], [6]][z];
    body =
      z === 4
        ? grid(s.activation, "Held-out examples × first 16 units", t)
        : lines(
            z < 2
              ? ["train", "held-out"]
              : [z === 2 ? "L2 norm" : "activation RMS change"],
            cols(idx),
            t,
            600,
            "Optimizer updates · " + figures[k][1][z],
          );
    caption =
      z === 4
        ? "Pink positive, mint negative."
        : `Update ${s.curve[t][0]} · Accuracy gap ${fmt(s.curve[t][2] - s.curve[t][4])}. Final measurements below.`;
    facts = ["train_accuracy", "held_accuracy", "delayed_event"];
  } else {
    body =
      z === 0
        ? pair(grid(s.clean, "Clean", t, 1), grid(s.corrupt, "Corrupted", t, 1))
        : z === 1
          ? lines(
              ["training", "held-out"],
              [s.salience, s.effects],
              t,
              11,
              "Unit index · mean change in true-label logit margin",
            )
          : table(
              ["Condition", "Class 0 logit", "Class 1 logit"],
              Object.entries(s.examples).map(([name, v]) => [
                name,
                ...v[t].map(fmt),
              ]),
            );
    caption = `${z === 1 ? "Unit" : "Held-out example"} ${t} · Selected unit ${s.selected}, control ${s.control}. Pink activations are positive and mint negative. The patch replaces one corrupted activation with its clean value.`;
    facts = ["margin_gain", "control_gain", "selected_accuracy"];
  }
  $("step").value = t + " / " + $("cursor").max;
  $("caption").textContent = caption;
  $("plot").innerHTML = body;
  $("facts").innerHTML = facts
    .map((a) => num(a, fmt(m[a].value), m[a].unit))
    .join("");
}

function evidence(r) {
  const d = r.experiment,
    p = d.protocol,
    v = r.verification,
    c = d.commit;
  const code =
    c === "uncommitted"
      ? "Uncommitted code"
      : `<a href="${repo}/blob/${c}/science/methods.py">methods.py · ${c.slice(0, 8)} ↗</a>`;
  return `<h3>Evidence &amp; interpretation</h3>
 <div class="callout"><strong class="${v.criterion_met ? "curt" : "warn"}">${v.finding}</strong><p>Hypothesis · ${esc(p.hypothesis)}</p>
 <p>Criterion · ${esc(p.criteria)}</p><small>Deterministic replay passed · ${v.replication}</small></div>
 <p>${esc(p.method)} ${esc(p.dataset)}</p>${eq(p)}<p>Baseline · ${esc(p.baseline)}</p>
 <p>Criticism · ${esc(p.limitations)}</p><p>Next test · ${esc(p.revision)}</p>
 <div class="opts"><a href="#atlas/${nodeRoute("Evidence", id(r))}">Evidence graph →</a>
 <a href="#${active === "engine" ? "lab" : "engine"}/${id(r)}">${active === "engine" ? "Inspect the algorithm" : "Trace this run"} →</a> ${code}</div>
 ${det(
   "Measurements · units, sample sizes and direction",
   table(
     ["Metric", "Value", "Unit", "n", "Direction", "Uncertainty"],
     Object.values(r.metrics).map((m) => [
       pretty(m.name),
       fmt(m.value),
       esc(m.unit),
       m.n,
       esc(m.direction),
       esc(m.uncertainty || "—"),
     ]),
   ),
 )}
 ${det(
   "Reproducibility · code, inputs and hashes",
   `<p>Independent check · ${esc(v.check)}. Worker replay excludes timings. The ZIP includes the synthetic input recipe, traces and manifest.</p>
 <p class="hash">SHA-256 · ${r.sha256}</p>${pre("python engine.py verify " + id(r) + ".zip\npython engine.py reproduce " + id(r) + ".zip --portable")}${pre(d)}${pre(r.provenance)}${pre(r.hashes)}`,
 )}
 <div class="opts"><button id="download" class="primary">Download verified ZIP ↓</button>
 <button id="claim">Paper Lab claim ↓</button><span id="receipt" role="status" class="mono"></span></div>`;
}
function downloads(r) {
  $("download").onclick = async () => {
    const bytes = from64(r.binary);
    if ((await hash(bytes)) !== r.sha256) {
      $("receipt").textContent = "Digest mismatch. Blocked.";
      return;
    }
    save(id(r) + ".zip", bytes);
    $("receipt").textContent = "SHA-256 matches ledger";
  };
  $("claim").onclick = () =>
    save("claim.json", JSON.stringify(r.claim, null, 2));
}
function comparison(rows, p) {
  const comps = D.comparison.filter((x) => x.method === k),
    front = comps.flatMap((x) => x.frontier);
  const detail = table(
    [
      "Run",
      "Seed",
      p.knob,
      pretty(p.primary),
      "Criterion",
      "CPU · s",
      "Frontier",
    ],
    rows.map((r) => [
      `<a href="#lab/${id(r)}">${id(r).slice(0, 7)}</a>`,
      r.experiment.seed,
      val(r),
      fmt(r.metrics[p.primary].value),
      r.verification.criterion_met ? "Met" : "Unmet",
      fmt(r.provenance.usage.cpu_s),
      front.includes(id(r)) ? "Yes" : "—",
    ]),
    rows.indexOf(b),
  );
  return det(
    "Compare all " + rows.length + " runs · " + pretty(p.primary),
    detail +
      table(
        [p.knob, "n", "Mean", "Sample SD", "Paired Δ", "Pairs"],
        comps.map((x) => [
          x.parameter,
          x.n,
          fmt(x.mean),
          fmt(x.sd),
          fmt(x.paired_delta),
          x.pairs,
        ]),
      ) +
      `<p>Paired Δ uses seed matches against ${p.knob} = ${p.values[0]}. Descriptive only. ${k === "attention" ? "Context changes also change the sampled tensors." : ""} Frontier means nondominated on the displayed metric and first worker CPU time. Single-run costs are noisy.</p>`,
    true,
  );
}
async function post(payload) {
  const res = await fetch("/", {
    method: "POST",
    headers: { "X-Lab": token, "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok)
    throw Error("Job request denied. Check the values and ledger limit.");
  return res.json();
}
async function runLocal(params) {
  const turn = version;
  try {
    let res = await post(params);
    const target = res.id;
    $("localStatus").textContent = "Submitted";
    while (turn === version) {
      const j = res.jobs.find((j) => j.id === target);
      if (j) {
        $("localStatus").textContent = j.status;
        if (
          ![
            "Experiment queued",
            "Experiment running",
            "Experiment completed",
            "Verification pending",
          ].includes(j.status)
        ) {
          location.hash = route(j.sha256 ? "lab" : "engine", target);
          location.reload();
          return;
        }
        if ($("cancelJob")) {
          $("cancelJob").hidden = false;
          $("cancelJob").onclick = () =>
            post({ op: "cancel", id: target }).catch(() => {});
        }
      }
      await new Promise((r) => setTimeout(r, 200));
      if (!res.busy && j?.status !== "Experiment queued")
        throw Error("Worker stopped. Inspect the local ledger.");
      res = await post({ op: res.busy ? "status" : "work" });
    }
  } catch (e) {
    if ($("localStatus")) $("localStatus").textContent = e.message;
  }
}
function configure(p) {
  return det(
    token ? "Configure a local CPU run" : "Configure a new run · local CLI",
    `<div class="opts"><label>Seed <input type="number" min="0" max="4294967295" step="1" required id="seedInput" value="${b ? b.experiment.seed : 7}"></label>${select(
      "setting",
      p.values.map((x) => [x, x]),
      b ? val(b) : p.values[0],
      p.knob,
    )}
 ${token ? '<button class="primary" id="launch">Run on CPU</button><button hidden id="cancelJob">Cancel</button>' : ""}<span role="status" id="localStatus"></span></div>
 <p>Run these commands from the science folder. The ledger reuses identical jobs. Use a fresh ledger for a separate measurement.</p><pre id="cmd" tabindex="0"></pre>`,
    !!token,
  );
}
function wireConfig() {
  function update() {
    let seed = +$("seedInput").value,
      value = +$("setting").value,
      ok = $("seedInput").checkValidity();
    $("cmd").textContent = ok
      ? `python engine.py spec ${k} --seed ${seed} --value ${value} > protocol.json
python engine.py queue protocol.json --home study
python engine.py work --home study
python local.py study`
      : "Enter an unsigned 32-bit seed";
    if (token) {
      $("launch").disabled = !ok;
      $("launch").onclick = () =>
        runLocal({ op: "queue", key: k, seed, value });
    }
  }
  $("seedInput").oninput = update;
  $("setting").onchange = update;
  update();
}
function rails(page) {
  const opts = order
    .map((key) => option(key, P[key].title, key === k))
    .join("");
  return `<select id="mobile" aria-label="Select experiment" class="mobile">${opts}</select>
 <aside class="rail"><div class="over">Experiments / ${order.length}</div>${order.map((key, j) => `<a class="${k === key ? "active" : ""}" href="#${page}/${key}"><span class="num">0${j + 1}</span>${P[key].title}</a>`).join("")}
 <div class="links"><small>Local education<br>Synthetic inputs · CPU</small>
 <a href="${methodURL(k)}">Conceptual path ↗</a><a href="#engine/controls">Benchmark controls ↗</a></div></aside>`;
}
function shell(page, body) {
  $("panel").innerHTML =
    `<div class="shell">${rails(page)}<section class="desk">${body}</section></div>`;
  $("mobile").onchange = (e) => (location.hash = route(page, e.target.value));
}
function choose() {
  const p = P[k],
    rows = matching(k);
  return `<div class="row"><h2>${p.title}</h2>${b ? mono("RUN / " + id(b).slice(0, 8)) : ""}</div><p>${p.question}</p>
 ${
   b
     ? `<div class="opts">${select(
         "run",
         rows.map((r) => [
           id(r),
           "Seed " +
             r.experiment.seed +
             "   /   " +
             p.knob +
             " " +
             val(r) +
             (token ? " · " + id(r).slice(0, 5) : ""),
         ]),
         id(b),
         "Run",
       )}
 <a class="chip" href="${methodURL(k)}">Explore theory ↗</a>
 <span class="end mono ${b.verification.criterion_met ? "curt" : "warn"}">Criterion ${b.verification.criterion_met ? "met" : "unmet"}</span></div>`
     : "<p>No verified runs for this method.</p>"
 }`;
}
function lab() {
  const p = P[k];
  shell(
    "lab",
    choose("lab") +
      (b
        ? '<figure id="figure"></figure><div id="facts" class="statline"></div>' +
          (k === "decode"
            ? det(
                "Calculate residual mass · browser",
                `<p>Adjust draft mass for symbol 0. The remaining masses rescale proportionally. This is an exact one-step calculation, separate from the recorded experiment.</p>
  <label>Draft q₀ <input type="range" id="calc" min="0" max="100" value="13"></label><p class="mono" id="balance"></p>`,
              )
            : "")
        : "") +
      configure(p) +
      (b ? comparison(matching(k), p) + evidence(b) : ""),
  );
  if (b) {
    setupPlot();
    downloads(b);
    $("run").onchange = (e) => (location.hash = "#lab/" + e.target.value);
    if ($("calc")) {
      $("calc").oninput = () => {
        let x = +$("calc").value / 100,
          q = b.state.q.map((v, i) =>
            i ? (v * (1 - x)) / (1 - b.state.q[0]) : x,
          );
        let w = q.map((v, i) => Math.max(0, b.state.p[i] - v)),
          sum = w.reduce((a, c) => a + c);
        $("balance").textContent =
          "q₀ = " +
          fmt(x) +
          " · Rejection = " +
          fmt(sum) +
          " · Conditional law = " +
          w.map((v) => fmt(v / sum)).join(" / ");
      };
      $("calc").oninput();
    }
  }
  wireConfig();
}
function controls() {
  const h = D.external.harbor,
    a = D.external.alchemy;
  return `<section class="well"><div class="over">Infrastructure tests only</div><h3>Harbor · separate verifier</h3>
 <p>Version ${h.version} ran the original residual-mass task on a standard Linux runner. <a href="${h.ci}">Open job log ↗</a></p>
 ${table(
   ["Agent", "Artifact", "Reward"],
   h.trials.map((x) => [
     x.agent,
     x.agent === "oracle" ? "Computed correction" : "Uniform control",
     x.reward,
   ]),
 )}
 ${det("Phases and artifact checksums", pre(h))}
 <h3>FanML-Alchemy · synthetic replies</h3>
 <p>${a.questions} questions in two orders. ${a.settings} Coverage below is from the official scorer.</p>
 ${table(
   ["Fixture", "Readable", "Invalid", "Missing"],
   ["permuted", "damaged", "absent"].map((k) => [
     k,
     a[k].readable,
     a[k].invalid,
     a[k].missing,
   ]),
 )}
 ${det("Aggregate pairs and order sensitivity", `<p>Each pair of integers is a numerator and denominator. Agreement uses pairs with two readable orders. Fixture scores carry no inference about model ability. Forecasts are suppressed.</p>${pre(a)}`)}
<p>FantasticML official evaluations · 0. <a href="#atlas">Inspect resource requirements →</a></p></section>`;
}
function timeline(job) {
  return `<div class="timeline">${job.events
    .map(
      (
        x,
      ) => `<div><div class="row"><strong>${esc(x.state)}</strong><small>${esc(x.time.slice(11, 23))} UTC</small></div>
 <p>${esc(x.role)} · ${esc(x.detail)}</p></div>`,
    )
    .join("")}</div>`;
}
function engine(part) {
  const failed = D.jobs.filter(
    (j) => !j.sha256 || j.events.some((e) => e.state === "Failed"),
  );
  const other = failed.find((j) => j.id === part);
  const job = other || D.jobs.find((j) => b && j.id === id(b));
  const jobLink = (i) =>
    `<a class="chip ${i === job?.id ? "active" : ""}" href="#engine/${i}">${i.slice(0, 8)}</a>`;
  const incidents = det(
    "Unverified jobs and failures · " + failed.length,
    failed.length
      ? failed.map((j) => `<p>${jobLink(j.id)} ${esc(j.status)}</p>`).join("")
      : "<p>No failures or pending jobs in this ledger. An unmet criterion is a valid finding.</p>",
  );
  let body = `<div class="group"><a href="#engine/${k}" class="chip">Lifecycle</a><a href="#engine/controls" class="chip">Harbor &amp; Alchemy</a>${token ? '<button id="refresh">Refresh ledger</button>' : ""}</div><br>`;
  if (part === "controls") body += controls();
  else if (other && !other.sha256) {
    body += `<h2>${esc(other.status)}</h2>${timeline(other)}`;
    if (token && other.status === "Failed")
      body +=
        '<button id="retry">Retry once</button><output id="localStatus"></output>';
  } else {
    body += choose("engine");
    if (b) {
      const u = b.provenance.usage;
      body += `<div class="statline">${num("Worker CPU", fmt(u.cpu_s), "seconds") + num("Method wall time", fmt(u.wall_s), "seconds") + num("Worker peak RSS", fmt(u.peak_kib / 1024), "MiB")}</div>
   <small>First worker · ${esc(u.cpu_model)} · €0 services · energy unmeasured</small>
   <div class="well"><div class="over">Execution dependencies</div>${matching(k)
     .filter(
       (r) =>
         r.provenance.dependencies.length ||
         !D.jobs.some((j) => j.parents.includes(id(r))),
     )
     .map(
       (r) =>
         `<div class="data-row group">${mono("Seed " + r.experiment.seed)} ${r.provenance.dependencies.map(jobLink).join(" + ")} ${r.provenance.dependencies.length ? "→" : ""} ${jobLink(id(r))}</div>`,
     )
     .join(
       "",
     )}<p>Each arrow requires a verified parent artifact. It encodes scheduling only.</p></div>
   <h3>Execution log · ${job.events[0].time.slice(0, 10)}</h3><p>One CPU slot. Roles below are deterministic software. No model calls or code edits.</p>
   ${timeline(job)} ${evidence(b)}`;
    }
  }
  shell("engine", body + incidents);
  if ($("run"))
    $("run").onchange = (e) => (location.hash = "#engine/" + e.target.value);
  if ($("download")) downloads(b);
  if ($("refresh")) $("refresh").onclick = () => location.reload();
  if ($("retry"))
    $("retry").onclick = () => runLocal({ op: "retry", id: other.id });
}

const levels = [
  "Landscape",
  "Domains",
  "Problems",
  "Methods",
  "Mechanisms",
  "Experiments",
  "Evidence",
];
function graphLink(i, lab = null) {
  return `<a href="#atlas/${i}">${esc(lab ?? G.nodes[i].label)}</a>`;
}
function graphMap(tasks, domains) {
  return `<figure><figcaption><span>FIG. 07</span>Problems by domain</figcaption>
 <div class="legend">○ Official task <span class="signal">◆ Related local study</span><span>Grouping only · no ranking</span></div>
 ${domains
   .map(
     (d) =>
       `<div class="tree">${graphLink(d.id)}<div class="track">${tasks
         .filter((t) => t.domain === d.label)
         .map(
           (t) =>
             `<a href="${taskURL(t)}" title="${esc(t.title)}" aria-label="${esc(t.title)}" class="${t.related ? "linked" : ""}"></a>`,
         )
         .join("")}</div></div>`,
   )
   .join("")}
 <p id="hint" class="mono">Choose a domain or a point to inspect its connections.</p></figure>`;
}
function taskInfo(t) {
  const e = t.environment,
    r = D.registry;
  return `<p>${esc(t.domain)} · ${esc(t.concept)} · Editorial reading</p><h3>${esc(t.question)}</h3>
 <p>Motivation · ${esc(t.motivation)}. A separate container evaluates a code submission under task-specific limits. Reward type · ${pretty(t.reward_type)}.</p>
 <div class="statline">${num("CPUs", e.cpus, e.os) + num("Memory", e.memory_mb / 1024, "GiB requested") + num("GPUs", e.gpus, t.hardware)}</div>
 <div class="callout"><strong class="warn">${esc(t.resource)} · Official run blocked</strong>
 <p>The task exceeds the CPU study budget. Agent eligibility, network controls and isolation have not been certified. Exact minimum VRAM and image dependencies are unverified.</p></div>
 ${det("Environment specification · " + t.download + " image download", pre({ environment: e, agent_seconds: t.agent_s, verifier_seconds: t.verifier_s, task_toml_blob: t.blob }))}
 <div class="opts"><a href="${t.source}/task.toml">Pinned configuration ↗</a>
 <a href="${D.references[t.id] || r.taxonomy}">Official references ↗</a>
 <a href="${r.source}/THIRD_PARTY_NOTICES.md#${t.id}">License notices ↗</a>
 ${t.related ? `<a href="${methodURL(t.related)}">Related study →</a>` : "<small>No related local experiment</small>"}</div>`;
}
const related = {
  heat: [home + "instruments/field-lab/", "Field Lab"],
  place: [home + "work/geometry-lab/", "Geometry Lab"],
  patch: ["https://github.com/jorgescu/agent-trace-lab", "Agent Trace Lab"],
  grok: [repo, "Evaluation Lab"],
  attention: [home + "infrastructure/lab/", "Infra Lab"],
  decode: ["https://github.com/jorgescu/chronos-lab", "Chronos Lab"],
};
function studyPath(key) {
  const p = P[key];
  return `<h3>Suggested reading path</h3><p>Editorial sequence. These links do not assert scientific dependence.</p>
 <div class="group">${G.paths[key].map((i) => graphLink(i)).join(" › ")}</div>
 ${eq(p)}<p>${esc(G.nodes[G.paths[key].at(-2)].detail)}</p><p>${esc(p.limitations)}</p>
 <div class="opts"><a href="#lab/${key}">Open local study →</a><a href="${p.reference}">Read related paper ↗</a>
 <a href="${related[key][0]}">Explore ${related[key][1]} ↗</a></div>`;
}
function atlas(part) {
  const n = Object.hasOwn(G.nodes, part) ? G.nodes[part] : G.nodes[G.root];
  const tasks = D.registry.tasks,
    nodes = Object.values(G.nodes),
    domains = nodes
      .filter((x) => x.type === "ResearchDomain")
      .sort((a, b) => a.label.localeCompare(b.label));
  const hits = G.edges.filter(([a, rel, b]) => a === n.id || b === n.id);
  let body = `<div class="opts"><input type="search" id="search" aria-label="Search graph" placeholder="Search concepts, tasks, evidence…" value="${esc(filterText)}">
 ${select("domain", [["", "All domains"], ...domains.map((d) => [d.label, d.label])], domain, "Scope")}
 ${select("level", [["", "All levels"], ...levels.map((v, i) => [String(i), i + " · " + v])], level, "Zoom")}
 <button id="clear">Reset</button></div><div id="results" aria-live="polite"></div>
 <section><div class="opts">${graphLink(G.root, "Landscape")} <span class="badge">Level ${n.level} / ${levels[n.level]}</span>
 ${mono(n.type)}<button class="end" id="exportGraph">Graph JSON ↓</button></div>
 <h2>${esc(n.label)}</h2>`;
  if (n.level === 0) {
    body += `<p>${tasks.length} tasks · ${domains.length} domains · revision ${D.registry.pin.slice(0, 8)}. No official runs. The local studies use original protocols and inputs.</p>${graphMap(tasks, domains)}
   <h3>Follow a local study</h3><div class="opts">${order.map((key) => graphLink(G.paths[key][0])).join(" ")}</div>`;
  } else if (n.type === "BenchmarkTask")
    body += taskInfo(tasks.find((t) => t.id === n.route));
  else if (n.detail && n.type !== "MathematicalObject")
    body += `<p>${esc(n.detail)}</p>`;
  const run = D.runs.find((r) => id(r) === n.route);
  if (run)
    body += `<div class="opts"><a href="#lab/${n.route}">Open run →</a><a href="#engine/${n.route}">Evidence and verification →</a></div>`;
  const keys = order.filter(
    (key) => G.paths[key].includes(n.id) || n.route === key,
  );
  for (const key of keys) body += studyPath(key);
  if (n.type === "PaperReference")
    body += `<p><a href="${n.label}">Open publication ↗</a></p>`;
  body +=
    `<h3>Connections · ${hits.length}</h3><p>Read → from this node and ← toward it.</p>` +
    table(
      ["Relation", "Node", "Level", "Provenance"],
      hits.map(([a, rel, c, src]) => {
        const to = n.id === a ? c : a;
        const source = src.startsWith("https:")
          ? `<a href="${src}">Official ↗</a>`
          : src.endsWith(".py")
            ? `<a href="${repo}/blob/main/science/${src}">${src}</a>`
            : src === "Editorial interpretation"
              ? src
              : `<a href="#engine/${src}">Run ${src.slice(0, 8)}</a>`;
        return [
          (n.id === a ? "→ " : "← ") + pretty(rel),
          graphLink(to),
          G.nodes[to].level,
          source,
        ];
      }),
    ) +
    "<small>" +
    D.registry.canary +
    "</small></section>";
  $("panel").innerHTML = body;
  function search() {
    domain = $("domain").value;
    level = $("level").value;
    filterText = $("search").value;
    if (!(domain || level || filterText.trim())) {
      $("results").innerHTML = "";
      return;
    }
    const query = filterText.toLowerCase().trim(),
      taskset = tasks.filter((t) => !domain || t.domain === domain);
    const routes = new Set(taskset.flatMap((t) => [t.id, t.related]));
    const ids = new Set(
      taskset.flatMap((t) => (t.related ? G.paths[t.related] : [])),
    );
    const labels = new Set([
      domain,
      ...taskset.flatMap((t) => [t.concept, t.hardware]),
    ]);
    for (let r of D.runs)
      if (routes.has(r.experiment.algorithm)) routes.add(id(r));
    const rows = nodes
      .filter((x) => {
        if (
          domain &&
          !routes.has(x.route) &&
          !ids.has(x.id) &&
          !labels.has(x.label)
        )
          return false;
        if (level && x.level !== +level) return false;
        const task = taskset.find((t) => t.id === x.route);
        return [
          x.type,
          x.label,
          x.detail,
          x.route,
          task?.question,
          task?.concept,
          task?.resource,
        ]
          .join(" ")
          .toLowerCase()
          .includes(query);
      })
      .sort((a, b) => a.level - b.level || a.label.localeCompare(b.label));
    $("results").innerHTML =
      `<div class="well">${rows.length ? rows.length + " matches" : "No matches. Try another scope or level."}
  <div class="tasklist">${rows.map((x) => `<a class="node" href="#atlas/${x.id}"><small>L${x.level} · ${x.type}</small>${esc(x.label)}</a>`).join("")}</div></div>`;
  }
  function clear() {
    for (const id of ["domain", "search", "level"]) $(id).value = "";
    search();
  }
  $("search").oninput = search;
  $("domain").onchange = search;
  $("level").onchange = search;
  $("clear").onclick = clear;
  $("results").onclick = (e) => {
    if (e.target.closest("a")) {
      domain = level = filterText = "";
      setTimeout(clear, 0);
    }
  };
  $("exportGraph").onclick = () =>
    save("atlas.json", JSON.stringify({ canary: D.registry.canary, ...G }));
  document
    .querySelectorAll(".track a")
    .forEach(
      (x) =>
        (x.onfocus = x.onmouseenter = () => ($("hint").textContent = x.title)),
    );
  search();
}
function render() {
  version++;
  const [page, part = ""] = location.hash.slice(1).split("/");
  active = Object.hasOwn(names, page) ? page : "lab";
  const chosen = D.runs.find((x) => id(x) === part);
  if (chosen) k = chosen.experiment.algorithm;
  if (order.includes(part)) k = part;
  if (active === "atlas") {
    const r = G.nodes[part]?.route,
      linked = D.runs.find((x) => id(x) === r);
    if (order.includes(r)) k = r;
    if (linked) {
      k = linked.experiment.algorithm;
      b = linked;
    }
  }
  b = chosen || (b?.experiment.algorithm === k ? b : matching(k)[0]);
  $("nav").innerHTML = Object.entries(names)
    .map(
      ([p, title]) =>
        `<a href="${route(p, p === "atlas" ? "" : b ? id(b) : k)}" ${p === active ? 'aria-current="page"' : ""}>${title}</a>`,
    )
    .join("");
  const over = {
    lab: "01  /  Experiment workspace",
    atlas: "02  /  Research landscape",
    engine: "03  /  Execution ledger",
  };
  const tag =
    active === "atlas"
      ? Object.keys(G.nodes).length + " nodes · " + G.edges.length + " edges"
      : token
        ? "Local CPU controls"
        : "Historical replay · " + D.runs.length + " runs";
  const sub = {
    lab: "Making machine learning discovery inspectable.",
    atlas: "Mapping the frontier of machine intelligence.",
    engine: "From hypothesis to verifiable evidence.",
  };
  document.title = names[active] + " · Inspectable Science";
  $("main").innerHTML =
    `<section class="hero"><div><div class="over">${over[active]}</div><h1>${names[active]}</h1></div><div class="aside"><span class="badge">${tag}</span><p>${sub[active]}</p></div></section><div id="panel"></div>`;
  ({ lab, atlas, engine })[active](part);
  if (version > 1) $("main").focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
(async function start() {
  try {
    const a = $("archive"),
      bytes = await new Response(
        new Blob([from64(a.textContent)])
          .stream()
          .pipeThrough(new DecompressionStream("gzip")),
      ).arrayBuffer();
    if ((await hash(bytes)) !== a.dataset.sha) throw Error("Digest mismatch");
    D = JSON.parse(new TextDecoder().decode(bytes));
    P = D.protocols;
    G = D.graph;
    if (
      D.version !== 1 ||
      !D.runs.every((r) => r.experiment.kind === "local_education")
    )
      throw Error("Unsupported evidence category");
    window.addEventListener("hashchange", render);
    window.addEventListener("resize", () => {
      if ($("plot")) drawPlot();
    });
    render();
  } catch (error) {
    $("main").textContent =
      "Archive unavailable. Use a current browser over HTTPS, localhost or open the standalone HTML. " +
      error.message;
  }
})();
