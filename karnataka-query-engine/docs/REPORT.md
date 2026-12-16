# Project Report: Query Engine over a Map of Karnataka Districts using Backward Chaining

## 1. Problem Statement

Geographic relationships between administrative districts—such as shared borders, multi-hop connectivity, administrative divisions, coastal access, and shortest land routes—are naturally expressed as logical facts and rules rather than hard-coded lookup tables. The goal of this project is to build a standalone, dependency-free **backward-chaining query engine** over all 31 districts of Karnataka, paired with an interactive visual web interface and CLI.

## 2. Objectives

1. Encode Karnataka's 31 districts (using `bengaluru_south` for former Ramanagara), 4 divisions, coastal flags, and undirected district borders without duplicating border facts.
2. Implement a goal-driven backward-chaining inference engine from scratch in Python (unification, variable renaming, backtracking, `neq`, negation as failure, iterative-deepening `route`, and structured proof trees).
3. Provide clear, actionable error messages for syntax errors, unknown districts, and unknown rules.
4. Build an offline-capable, responsive, keyboard-accessible web UI with a zoomable schematic map, guided query builder, step-by-step route animation, and interactive proof tree playback.

## 3. System Architecture

```text
+-------------------------------------------------------------------+
|                        User Interfaces                            |
|   Web Browser (web/index.html, styles.css, app.js)  |  CLI REPL   |
+---------------------------------+-------------------+-------------+
                                  | HTTP GET /graph, /query?q=...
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
|   Facts: border/2, district/1, in_division/2, coast/1             |
|   Rules: adjacent, same_division, common_neighbour, two_hops,     |
|          inter_division_border, landlocked, coastal_district      |
+-------------------------------------------------------------------+
```

## 4. Knowledge Representation

### 4.1 Facts
- `district(D)` — Declares each of the 31 Karnataka districts.
- `in_division(D, Div)` — Maps each district to `belagavi` (7), `kalaburagi` (7), `bengaluru` (9, including `bengaluru_south`), or `mysuru` (8).
- `coast(D)` — Marks the 3 coastal districts: `uttara_kannada`, `udupi`, and `dakshina_kannada`.
- `border(A, B)` — Stores each undirected district border **exactly once** (validated at load time so no self-borders or reversed duplicates exist).

### 4.2 Rules & Built-ins
- `adjacent(X, Y)` — Symmetry derived from `border(X, Y)` and `border(Y, X)`.
- `coastal_district(X) :- coast(X)`
- `landlocked(X) :- district(X), not(coast(X))`
- `same_division(X, Y) :- in_division(X, D), in_division(Y, D), neq(X, Y)`
- `common_neighbour(X, Y, Z) :- adjacent(X, Z), adjacent(Y, Z), neq(X, Y)`
- `two_hops(X, Y) :- adjacent(X, Z), adjacent(Z, Y), neq(X, Y), not(adjacent(X, Y))`
- `inter_division_border(X, Y) :- adjacent(X, Y), in_division(X, A), in_division(Y, B), neq(A, B)`
- Built-ins: `neq(A, B)`, `not(Goal)` (negation as failure), and `route(Start, End, Path)` (iterative deepening).

### 4.3 Borders Flagged for Verification
Because district boundaries around newly created or renamed districts can be subtle at tri-junctions, the following borders are explicitly documented in `engine.UNCERTAIN_BORDERS` and in the UI footer for verification against an official Survey of India / Government of Karnataka map:
1. `vijayanagara <-> raichur` (not stored; post-2021 Ballari/Vijayanagara split near Gangavati and Kampli)
2. `ballari <-> chitradurga` (stored; post-2021 boundary between Sandur/Ballari and Molakalmuru)
3. `chikkamagaluru <-> tumakuru` (stored; Kadur and Chikkanayakanahalli boundary near Hosadurga/Arsikere)
4. `bengaluru_south <-> bengaluru_rural` (stored; Magadi–Nelamangala boundary after Ramanagara renaming)
5. `bengaluru_urban <-> kolar` (not stored; Hoskote in Bengaluru Rural separates them)

## 5. Inference Engine Algorithm

1. **Goal Selection**: `prove(goals, s)` takes the leftmost goal `G` and remaining goals `rest`.
2. **Unification (`unify`)**: Resolves bound variables via `walk()` and attempts to match `G` against each clause head in `KB`. Substitutions are immutable dictionaries (`{**s, var: val}`), so backtracking never leaks failed bindings.
3. **Variable Renaming (`rename`)**: Every matched clause receives a unique counter suffix (`_0`, `_1`, ...) so repeated uses of the same rule (e.g., `adjacent`) never collide.
4. **Backtracking via Generators**: `prove` yields solutions lazily with `yield` and `yield from`. If a subgoal or continuation goal fails, Python resumes the previous generator frame and tries the next matching clause.
5. **Negation as Failure (`not`) & `neq`**: `not(G)` succeeds only when `prove([G], s)` yields no solutions. `neq(A, B)` succeeds when `walk(A, s) != walk(B, s)`.
6. **Shortest Route (`route`)**: Uses **iterative deepening** (`limit = 0, 1, 2, ...`) over simple paths (`z not in seen`), guaranteeing no repeated districts and ensuring the first depth that succeeds returns shortest routes.
7. **Proof Tree Recording**: `query_with_proof()` attaches `_ProofRecorder` to capture every attempted goal, matched rule/fact, variable binding, and both **success** and **failure** branches for step-by-step playback in the UI.

## 6. Worked Example

Query: `adjacent(hassan, X), coastal_district(X)`

1. The engine proves `adjacent(hassan, X)` first.
2. Using `border(hassan, mandya)`, it binds `X = mandya` and attempts `coastal_district(mandya)` -> `coast(mandya)` **fails** (no fact).
3. It backtracks to `mysuru` (**fails** `coast`), then `kodagu` (**fails** `coast`).
4. Next it binds `X = dakshina_kannada`, proves `coastal_district(dakshina_kannada)` via `coast(dakshina_kannada)` -> **succeeds**, returning `X = dakshina_kannada`.

## 7. Testing

All automated tests run via `python -m unittest discover -s tests -t . -v` (`tests/test_engine.py` and `tests/test_server.py`), verifying:
- Fact counts (31 districts, 4 divisions, 3 coastal districts, `bengaluru_south`, unique borders)
- Border symmetry via `adjacent`
- False queries and conjunctions
- Negation as failure (`landlocked`, `two_hops`) and `neq` (`same_division`, `common_neighbour`)
- Iterative-deepening shortest routes without repeated districts
- Proof tree recording of both succeeded and failed branches
- Syntax and semantic validation errors
- HTTP server endpoints (`/graph`, `/query`, `/`)

## 8. Limitations & Future Scope

- **Limitations**: The web map uses schematic coordinates rather than GIS shapefiles; border facts represent topological adjacency without highway distances or travel times.
- **Future Scope**: Taluk-level knowledge base, road distance / travel-time weighted shortest paths, and licensed GeoJSON district boundaries.

## 9. AI Use Disclosure

AI assistance (Gemini / Claude) was used during the design, implementation, and verification of this project, including refactoring the backward-chaining proof tree recorder, expanding the unit test suite, and designing the offline web interface. All code and outputs were reviewed and verified with automated tests and live browser inspection.
