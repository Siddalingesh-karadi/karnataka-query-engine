# Karnataka District Query Engine (Backward Chaining)

A logic-based query engine over a schematic map of all **31 districts of Karnataka** (using `bengaluru_south` for the former Ramanagara district), powered by a custom **backward-chaining inference engine** written from scratch in Python 3.8+ standard library with an offline HTML/CSS/JavaScript web interface.

## Features

- **Custom Inference Engine (`engine.py`)**: Goal-driven backward chaining with unification, variable renaming, generator-based backtracking, `neq/2`, negation as failure (`not/1`), iterative-deepening shortest `route/3`, and a structured proof tree recording both succeeded and failed branches.
- **Knowledge Base**: 31 districts, 4 administrative divisions (`belagavi`, `kalaburagi`, `bengaluru`, `mysuru`), 3 coastal districts, and undirected `border` facts stored once each.
- **Interactive Web UI (`web/`)**:
  - Zoomable, pannable schematic district map with hover tooltips and click-to-query
  - Guided dropdown query builder synced with a Prolog-style query text box
  - Step-by-step animated route drawing
  - Collapsible proof tree with Play, Pause, Next-step, Reset, and Collapse/Expand controls
  - Query history, curated examples, light/dark mode, and keyboard accessibility
- **Zero external dependencies**: Runs completely offline with Python 3.8+ standard library.

## How to Run

Open a terminal inside the `karnataka-query-engine` folder:

### 1. Start the Web App

On Windows:
```powershell
python server.py
```

On macOS / Linux:
```bash
python3 server.py
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. (You can also pass `PORT=8080` in the environment.)

### 2. Run the Interactive CLI

```powershell
python engine.py
```

Example CLI queries:
- `adjacent(shivamogga, X)`
- `route(bidar, chamarajanagar, P)`
- `trace two_hops(udupi, hassan)`
- `adjacent(hassan, X), coastal_district(X)`

### 3. Run Unit & Server Tests

```powershell
python -m unittest discover -s tests -t . -v
```

## Project Structure

- `engine.py` — Knowledge base (facts & rules), recursive parser, backward-chaining engine, proof-tree recorder, and CLI
- `server.py` — Python standard library HTTP server serving `web/` and JSON endpoints (`/graph`, `/query`)
- `web/` — Offline frontend (`index.html`, `styles.css`, `app.js`)
- `tests/` — Unit tests (`test_engine.py`, `test_server.py`)
- `docs/` — Architecture & project report (`REPORT.md`) and viva preparation (`VIVA.md`)

## Map Disclaimer

The web interface renders a **schematic topological map** (approximate district positions) rather than official Survey of India / Government of Karnataka polygon boundaries.
