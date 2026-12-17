# Project Report: Query Engine over a Map of Karnataka Districts using Backward Chaining

---

## 1. Abstract

This project implements a goal-driven **Backward-Chaining Inference Engine** over a knowledge base of all **31 districts of Karnataka** (using `bengaluru_south` for the former Ramanagara district), built entirely with the **Python 3.8+ standard library** and an offline **HTML, CSS, and vanilla JavaScript** web interface. Rather than storing pre-computed query results, the system represents district borders, administrative divisions, and coastal status as logical facts and derives relationships—such as border symmetry, shared neighbours, multi-hop connections, cross-division borders, landlocked status, and shortest paths—through unification, variable renaming, backtracking, negation as failure, and iterative deepening. An interactive web interface provides both an accurate **OpenStreetMap (ODbL) 31-district map** and a switchable **schematic network graph**, along with a guided query builder, step-by-step route animation, and collapsible proof-tree playback.

---

## 2. Problem Statement & Motivation

Spatial and administrative relationships—such as which districts share borders, which border crossings cross administrative divisions, or what shortest path connects two distant districts—are naturally declarative. Writing custom procedural loops for each question leads to rigid, duplicated code. A **logic-based query engine** separates **knowledge** (facts and rules) from **reasoning** (backward chaining), allowing arbitrary compound queries to be answered dynamically while exposing the exact proof trace—including failed branches and backtracking steps—for learning and inspection.

---

## 3. Objectives

1. Encode all **31 districts of Karnataka**, **4 administrative divisions**, **3 coastal districts**, and **69 undirected borders** without duplicating symmetric border entries.
2. Build a custom **backward-chaining inference engine** from scratch in Python (no third-party logic or graph libraries) supporting unification, variable renaming, generator-based backtracking, `neq/2`, negation as failure (`not/1`), and iterative-deepening `route/3`.
3. Record a structured **proof tree** showing both **succeeded** and **failed** reasoning branches.
4. Provide clear, user-friendly error messages for syntax errors, unknown districts/divisions, and unknown rules or wrong argument counts.
5. Deliver an offline, responsive, keyboard-accessible web application with:
   - Dual switchable maps (**District Map** with OpenStreetMap ODbL polygons and **Network** schematic graph),
   - Zoom, pan, hover tooltips, and click-to-query districts,
   - Guided dropdown query builder synced with a Prolog-style `?-` input box,
   - Step-by-step route animation and interactive **Play / Pause / Next-step** proof-tree playback,
   - Query history, curated examples, and light/dark modes.

---

## 4. System Architecture

```text
+-------------------------------------------------------------------+
|                        User Interfaces                            |
|   Web Browser (web/index.html, styles.css, app.js)  |  CLI REPL   |
+---------------------------------+-------------------+-------------+
                                  | HTTP GET /graph, /query?q=...,
                                  | /karnataka_districts.json
                                  v
+-------------------------------------------------------------------+
|                   HTTP Server (server.py)                         |
|   ThreadingHTTPServer (Python stdlib) + static asset handler      |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                 Query Parser & Validator (engine.py)              |
|   split_top(), parse(), _validate_goal(), name/arity checks       |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|            Backward-Chaining Inference Engine (engine.py)         |
|   prove() + unify() + walk() + rename() + paths() + ProofRecorder |
+---------------------------------+---------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
|                    Knowledge Base (engine.py)                     |
|   Facts: border/2 (69), district/1 (31), in_division/2, coast/1   |
|   Rules: adjacent, same_division, common_neighbour, two_hops,     |
|          inter_division_border, landlocked, coastal_district      |
+-------------------------------------------------------------------+
```

### Module Summary
- **`engine.py`** — Knowledge base facts and rules, recursive-descent parser, backward-chaining solver (`prove`), iterative-deepening path finder (`paths`), proof-tree collector (`_ProofRecorder`), and interactive CLI (`main`).
- **`server.py`** — Zero-dependency `ThreadingHTTPServer` serving `web/` assets (with path-traversal protection) and JSON API endpoints (`/graph`, `/query`). Automatically binds `0.0.0.0` when `PORT` is provided by cloud hosts such as Render.
- **`web/`** — Offline frontend (`index.html`, `styles.css`, `app.js`, and `karnataka_districts.json`).
- **`tests/`** — Automated unit and HTTP server test suites (`test_engine.py`, `test_server.py`).
- **`docs/`** — Project report (`REPORT.md`) and viva preparation (`VIVA.md`).

---

## 5. Knowledge Representation

### 5.1 Facts
- **`district(D)`** — Declares all 31 districts (`bengaluru_south` represents the former Ramanagara district).
- **`in_division(D, Div)`** — Assigns each district to one of 4 divisions:
  - `belagavi` (7): `belagavi`, `bagalkot`, `vijayapura`, `dharwad`, `gadag`, `haveri`, `uttara_kannada`
  - `kalaburagi` (7): `bidar`, `kalaburagi`, `yadgir`, `raichur`, `koppal`, `ballari`, `vijayanagara`
  - `bengaluru` (9): `bengaluru_urban`, `bengaluru_rural`, `bengaluru_south`, `tumakuru`, `kolar`, `chikkaballapura`, `chitradurga`, `davanagere`, `shivamogga`
  - `mysuru` (8): `mysuru`, `mandya`, `hassan`, `chamarajanagar`, `kodagu`, `chikkamagaluru`, `udupi`, `dakshina_kannada`
- **`coast(D)`** — Marks the 3 coastal districts: `uttara_kannada`, `udupi`, `dakshina_kannada`.
- **`border(A, B)`** — Stores **69 undirected district borders**, each recorded **exactly once** (validated at load time against unknown names, self-borders, and duplicate or reversed pairs).

### 5.2 Rules & Built-ins
| Predicate | Definition / Logic |
| :--- | :--- |
| `adjacent(X, Y)` | `border(X, Y)` or `border(Y, X)` (derives symmetry without infinite recursion) |
| `coastal_district(X)` | `coast(X)` |
| `landlocked(X)` | `district(X), not(coast(X))` |
| `same_division(X, Y)` | `in_division(X, D), in_division(Y, D), neq(X, Y)` |
| `common_neighbour(X, Y, Z)` | `adjacent(X, Z), adjacent(Y, Z), neq(X, Y)` |
| `two_hops(X, Y)` | `adjacent(X, Z), adjacent(Z, Y), neq(X, Y), not(adjacent(X, Y))` |
| `inter_division_border(X, Y)` | `adjacent(X, Y), in_division(X, A), in_division(Y, B), neq(A, B)` |
| `neq(A, B)` | Built-in inequality after resolving variable bindings |
| `not(Goal)` | Negation as failure (closed-world assumption) |
| `route(Start, End, Path)` | Iterative-deepening shortest simple path (`0..30` hops) |

### 5.3 Borders Flagged for Verification
Because administrative boundaries near newly carved or renamed districts can be subtle at tri-junctions, `engine.UNCERTAIN_BORDERS` (also inspectable in the web UI footer) flags 5 border pairs for verification against an official Survey of India / Government of Karnataka map:
1. `vijayanagara <-> raichur` (not stored; post-2021 Ballari/Vijayanagara split near Gangavati and Kampli)
2. `ballari <-> chitradurga` (stored; post-2021 boundary between Sandur/Ballari and Molakalmuru)
3. `chikkamagaluru <-> tumakuru` (stored; Kadur and Chikkanayakanahalli boundary near Hosadurga/Arsikere)
4. `bengaluru_south <-> bengaluru_rural` (stored; Magadi–Nelamangala boundary after Ramanagara renaming)
5. `bengaluru_urban <-> kolar` (not stored; Hoskote in Bengaluru Rural separates them)

---

## 6. Inference Engine Algorithm

1. **Parsing & Validation (`split_top`, `parse`, `_validate_goal`)**:
   Splits conjunctions at parenthesis depth 0, checks balanced parentheses, rejects empty arguments or bare constants at goal level, and verifies every predicate name/arity and district/division identifier.
2. **Goal Selection (`prove`)**:
   Selects the leftmost goal in `goals` and tries matching built-ins or `KB` clauses top to bottom.
3. **Variable Renaming (`rename`)**:
   Appends a unique counter (`_0`, `_1`, ...) to every variable inside a matched clause so multiple applications of the same rule never collide.
4. **Unification (`unify` & `walk`)**:
   Resolves variable chains via `walk()` and returns a fresh immutable substitution dictionary (`{**s, var: val}`) on match or `None` on mismatch. Because substitutions are never mutated in place, backtracking discards failed bindings automatically.
5. **Backtracking via Generators**:
   `prove` yields solutions lazily (`yield` / `yield from`). When a subgoal or subsequent conjunction goal fails, Python resumes the previous generator frame and tries the next clause.
6. **Negation as Failure (`not`)**:
   `not(G)` runs `prove([G], s)` and succeeds only if zero solutions are yielded.
7. **Shortest Route (`route` & `paths`)**:
   Runs iterative deepening (`limit = 0, 1, 2, ...`) over simple paths (`if z not in seen`), guaranteeing no repeated districts and ensuring the first successful depth yields shortest routes.
8. **Proof Tree Recording (`query_with_proof`)**:
   `_ProofRecorder` captures up to 450 proof nodes (goal, clause, variable bindings, status `success` or `failure`, and explanatory note) so users can inspect every successful derivation and failed backtrack branch.

---

## 7. Web Application & Dual-Map Interface

- **District Map (`web/karnataka_districts.json`)**: Pre-processed offline SVG polygons and centroids for all 31 Karnataka districts from **OpenStreetMap contributors (ODbL)**, colored by division with coastal accents.
- **Network View**: Switchable schematic node-and-edge graph explicitly labeled as schematic, useful for seeing all 69 border edges directly.
- **Guided Query Builder**: Dropdowns for predicate and arguments dynamically generate the query syntax in the `?-` input box, lowering the barrier for non-technical users while keeping full Prolog-style conjunctions available.
- **Interactive Visualization**: Zoom/pan (buttons, scroll wheel, drag), hover tooltips, click-to-query districts, animated step-by-step route arrows, and **Play / Pause / Next-step / Reset / Collapse** controls on the proof tree (highlighting the active district on the map at each step).
- **Accessibility & Persistence**: Responsive desktop/mobile grid, keyboard navigation (`Tab`, `Enter`/`Space` on districts, `+`/`-`/`0` zoom shortcuts), light/dark themes, and `localStorage` query history.

---

## 8. Worked Example

**Query**: `adjacent(hassan, X), coastal_district(X)`

1. The engine starts with the first goal `adjacent(hassan, X)`.
2. Matching `border(hassan, mandya)`, it binds `X = mandya` and moves to `coastal_district(mandya)`.
3. `coast(mandya)` has no matching fact -> **fails** and **backtracks**.
4. It tries `X = mysuru` (`coast(mysuru)` **fails**) and `X = kodagu` (`coast(kodagu)` **fails**).
5. Next it binds `X = dakshina_kannada`, proves `coastal_district(dakshina_kannada)` via `coast(dakshina_kannada)` -> **succeeds**.
6. Final answer: **`X = dakshina_kannada`**.

---

## 9. Testing & Verification

Automated tests are executed with:
```bash
python -m unittest discover -s tests -t . -v
```

All **15 unit and HTTP server tests** (`11` in `tests/test_engine.py`, `4` in `tests/test_server.py`) verify:
- **Facts**: 31 districts (`bengaluru_south` included, `ramanagara` absent), 4 divisions (7/7/9/8 split), 3 coastal districts, and 69 unique borders.
- **Symmetry**: `adjacent(A, B)` and `adjacent(B, A)` both succeed from single-entry `border` facts.
- **False Queries & Conjunctions**: non-adjacent checks, `coastal_district`, `common_neighbour`, `inter_division_border`.
- **Negation & Inequality**: `landlocked` (28 districts), `two_hops`, and `same_division` with `neq`.
- **Shortest Route**: Bidar to Chamarajanagar (`8` hops, no repeated districts), same-district `0`-hop route, and equal-length shortest routes.
- **Proof Tree**: Presence of both `success` and `failure` branches in `query_with_proof`.
- **Invalid Inputs**: Empty queries, unbalanced parentheses, trailing commas, bare atoms, unknown districts/divisions, unknown predicates, wrong arities, and invalid `route` arguments.
- **HTTP Endpoints**: `/graph`, `/query`, `/`, `/styles.css`, `/app.js`, `/karnataka_districts.json`, and `/favicon.ico`.

Frontend JavaScript syntax was additionally checked with `node --check web/app.js`.

---

## 10. Deployment

- **Local Web Server**: `python server.py` -> `http://127.0.0.1:8000`
- **Local CLI**: `python engine.py`
- **Cloud Hosting (Render)**: Configured with `Build Command: python --version` and `Start Command: python server.py`; `server.py` reads `PORT` from the environment and binds `0.0.0.0`.

---

## 11. Limitations & Future Scope

- **Limitations**: Borders represent topological adjacency without road distances or travel times; `UNCERTAIN_BORDERS` notes 5 post-split/tri-junction borders that should be checked against official Survey of India maps; the Network view is schematic.
- **Future Scope**: Taluk-level knowledge base, road distance / travel-time weighted shortest paths (`A*` / Dijkstra), and natural-language-to-query translation.

---

## 12. AI Use Disclosure

AI assistance (Claude / Gemini) was used during the development of this project for refactoring the backward-chaining proof-tree recorder, building the OpenStreetMap boundary extraction script, expanding the unit test suite, and designing the offline web interface and documentation. All code, tests, and data outputs were reviewed and verified using automated test runs.
