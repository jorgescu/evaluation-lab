# Architecture and decisions

## ADR 1 · Share the Evaluation Lab repository

The existing project checks split validity and calibration on generated data with NumPy 2.3.5. A modular science/ directory keeps its CLI, src/, top-level lock, CI and historical releases intact. The three products have separate entry points and a common versioned contract. The methods can run without SQLite or Atlas. The graph can be built with zero local runs. The CLI never requires the frontend. There is one browser shell with three deep-linkable routes.

## ADR 2 · Make provenance the join key

design.py defines the reviewed planner, hypotheses, budgets and manifest. methods.py implements the six algorithms. engine.py schedules, records, packages and audits. verify.py evaluates the observed outcomes outside the training process. atlas.py adds an editorial literature map, prerequisites and proposed next tests. build.py and previews.py publish reviewed artifacts. There is no autonomous planner, author or literature search agent. The critic is the explicit limitation and proposed revision of each protocol. No system records private model reasoning.

science.schema.json validates the public exchange object using JSON Schema 2020-12. Runtime checks also rederive the seed, input, parameters, protocol, source identity and experiment ID. Graph nodes share an envelope. Edge tuples contain source ID, predicate, target ID and provenance. Course sequences are editorial. A supports edge is bounded by its linked criterion and conditions. Unsupported relation types are reserved. No task rating, official reward or published baseline is inferred from a local score.

The agent contract for this release is a deterministic named event plus timestamp, action and observable evidence. The baseline/variant pair has an explicit scheduling dependency for the suite. A SQLite transaction and a POSIX lock allow one worker per ledger. A separate process repeats the computation. A hash mismatch blocks publication. Retries are manual and restricted. Raw private model runs are excluded from the public schema.

## ADR 3 · Static public replay and local computation

Python 3.12 and NumPy suffice. SQLite needs no server. Native SVG, HTML and JS share a compressed offline dataset. The public HTML has no control token. The loopback server adds a capability token at runtime. Guards check Host and Origin and accept only a finite set of commands. Publication pins the evidence inputs and the portfolio checks the final HTML and SVG digests. The portfolio does not clone or execute the experimental engine. No hosted backend, inference API, WebGL or telemetry service.

## ADR 4 · One-way integration

`python exchange.py FILE.zip` emits science-exchange/1. Join by id and artifact SHA-256. The nested claim validates against the Paper Lab sep/1 Claim subschema. Workload events use UTC and preserve dependencies. Resource usage distinguishes peak memory, CPU time, wall time, services and energy. Actions record the local actor and null model. The concept path is editorial. Field arrays use dimensionless positions and zero Dirichlet boundaries. Geometry uses unit squares and indexed nets.

| Receiver inspected | Version or location | Boundary |
|---|---|---|
| Evaluation Lab | ce93a8b · Python, uv, split protocol, CI and browser tests | Hosts the new modules. No changes to existing models. |
| Paper Lab and Field Lab | fb1e465 / 829beb3 · sep.schema.json, Node build, static solvers | Real Claim export. Full SEP only accepts the listed solvers and a null seed. Heat is a separate physical problem. |
| Chronos Lab | 5646a26 · TypeScript, esbuild, trace-v1 adapter | The adapter accepts only B#1 scheduler events. Export UTC workload events without inventing ticks or deadlines. |
| Agent Trace Lab | efbcff5 · Python, SQLite, closed actions | Exchange deterministic control events. No publication into its ledger. |
| Geometry Lab | 79dd140 · Geometry workbench | Discrete placement rectangles and netlist exported. No CAD or industrial placement verification. |
| Infra Lab | jorgescu.github.io/infrastructure | Static resource explorer and a related link. No invented cloud prices. |
| Faultline Queue and Machine Room | 2bac535 / b30e9cc · Java/PostgreSQL and ISA simulator | Existing independent instruments. No shared runtime required. |
| Loptr | No corresponding repository located in the accessible account inventory | Export concept_path for a future consumer. No receiver asserted. |

The public site is jorgescu.github.io, distinct from the older portfolio template. Pages starts with a prebuilt Astro distribution and adds independent instruments. During discovery the portfolio was receiving other releases. This integration targets the existing science installer and preserves the other paths. No unlocated repository has been classified as nonexistent.
