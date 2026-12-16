"""Query engine over a map of Karnataka districts using backward chaining.

Terms:
- lowercase identifier (e.g., `mysuru`, `belagavi`) -> constant atom
- Capitalised or `_`-prefixed identifier (e.g., `X`, `Path`, `_1`) -> logic variable
- `predicate(arg1, arg2, ...)` -> compound term represented as a tuple `(name, arg1, arg2, ...)`
"""

from itertools import count
import re

# ---------- 1. KNOWLEDGE BASE: the map (each border listed once) ----------
# All 31 districts of Karnataka. `bengaluru_south` represents the former Ramanagara district.
# Each undirected border between two districts is stored ONCE here; symmetry is
# derived at query time by the two `adjacent(X, Y)` rules below.
BORDERS = """
bidar: kalaburagi
kalaburagi: vijayapura yadgir
vijayapura: belagavi bagalkot raichur yadgir
belagavi: bagalkot gadag dharwad uttara_kannada
bagalkot: raichur koppal gadag
yadgir: raichur
raichur: koppal ballari
koppal: gadag ballari vijayanagara
gadag: dharwad haveri vijayanagara
dharwad: haveri uttara_kannada
uttara_kannada: haveri shivamogga udupi
haveri: shivamogga davanagere vijayanagara
vijayanagara: davanagere ballari chitradurga
ballari: chitradurga
davanagere: chitradurga shivamogga chikkamagaluru
chitradurga: chikkamagaluru tumakuru
shivamogga: chikkamagaluru udupi
udupi: chikkamagaluru dakshina_kannada
chikkamagaluru: tumakuru hassan dakshina_kannada
tumakuru: hassan mandya bengaluru_south bengaluru_rural chikkaballapura
hassan: mandya mysuru kodagu dakshina_kannada
dakshina_kannada: kodagu
kodagu: mysuru
mysuru: mandya chamarajanagar
mandya: chamarajanagar bengaluru_south
chamarajanagar: bengaluru_south
bengaluru_south: bengaluru_urban bengaluru_rural
bengaluru_urban: bengaluru_rural
bengaluru_rural: chikkaballapura kolar
chikkaballapura: kolar
"""

DIVISIONS = {
    "belagavi": "belagavi bagalkot vijayapura dharwad gadag haveri uttara_kannada",
    "kalaburagi": "bidar kalaburagi yadgir raichur koppal ballari vijayanagara",
    "bengaluru": "bengaluru_urban bengaluru_rural bengaluru_south tumakuru kolar "
                 "chikkaballapura chitradurga davanagere shivamogga",
    "mysuru": "mysuru mandya hassan chamarajanagar kodagu chikkamagaluru udupi dakshina_kannada",
}

COASTAL_DISTRICTS = ("uttara_kannada", "udupi", "dakshina_kannada")

# Borders flagged for verification against an official Survey of India / GoK map:
UNCERTAIN_BORDERS = [
    ("vijayanagara", "raichur", "Not stored; post-2021 Ballari/Vijayanagara split near Gangavati and Kampli."),
    ("ballari", "chitradurga", "Stored; post-2021 boundary between Sandur/Ballari and Molakalmuru should be verified."),
    ("chikkamagaluru", "tumakuru", "Stored; Kadur and Chikkanayakanahalli meet very close to Hosadurga/Arsikere."),
    ("bengaluru_south", "bengaluru_rural", "Stored; Magadi-Nelamangala boundary after Ramanagara renaming."),
    ("bengaluru_urban", "kolar", "Not stored; Hoskote (Bengaluru Rural) separates them."),
]

DISTRICT_LABELS = {
    "bagalkot": "Bagalkot",
    "ballari": "Ballari",
    "belagavi": "Belagavi",
    "bengaluru_rural": "Bengaluru Rural",
    "bengaluru_south": "Bengaluru South (Ramanagara)",
    "bengaluru_urban": "Bengaluru Urban",
    "bidar": "Bidar",
    "chamarajanagar": "Chamarajanagar",
    "chikkaballapura": "Chikkaballapura",
    "chikkamagaluru": "Chikkamagaluru",
    "chitradurga": "Chitradurga",
    "dakshina_kannada": "Dakshina Kannada",
    "davanagere": "Davanagere",
    "dharwad": "Dharwad",
    "gadag": "Gadag",
    "hassan": "Hassan",
    "haveri": "Haveri",
    "kalaburagi": "Kalaburagi",
    "kodagu": "Kodagu",
    "kolar": "Kolar",
    "koppal": "Koppal",
    "mandya": "Mandya",
    "mysuru": "Mysuru",
    "raichur": "Raichur",
    "shivamogga": "Shivamogga",
    "tumakuru": "Tumakuru",
    "udupi": "Udupi",
    "uttara_kannada": "Uttara Kannada",
    "vijayapura": "Vijayapura",
    "vijayanagara": "Vijayanagara",
    "yadgir": "Yadgir",
}

# ---------- 2. RULES: head :- body ----------
RULES = """
adjacent(X,Y) :- border(X,Y).
adjacent(X,Y) :- border(Y,X).
coastal_district(X) :- coast(X).
same_division(X,Y) :- in_division(X,D), in_division(Y,D), neq(X,Y).
common_neighbour(X,Y,Z) :- adjacent(X,Z), adjacent(Y,Z), neq(X,Y).
two_hops(X,Y) :- adjacent(X,Z), adjacent(Z,Y), neq(X,Y), not(adjacent(X,Y)).
inter_division_border(X,Y) :- adjacent(X,Y), in_division(X,A), in_division(Y,B), neq(A,B).
landlocked(X) :- district(X), not(coast(X)).
"""

BUILTIN_ARITIES = {
    "neq": 2,
    "not": 1,
    "route": 3,
}


# ---------- 3. PARSER ----------
def split_top(s):
    """Split a comma-separated string only at parenthesis depth 0."""
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                raise ValueError("Syntax error: unexpected closing parenthesis ')'")
        if ch == "," and depth == 0:
            if not cur.strip():
                raise ValueError("Syntax error: empty term before ','")
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if depth != 0:
        raise ValueError("Syntax error: unclosed parenthesis '('")
    if not cur.strip():
        raise ValueError("Syntax error: empty term or trailing comma")
    return parts + [cur]


def parse(s):
    """Parse a single predicate or atom string into a tuple or identifier."""
    s = s.strip().rstrip(".").strip()
    if not s:
        raise ValueError("Syntax error: empty term")
    m = re.fullmatch(r"([a-z][a-z0-9_]*)\((.*)\)", s, re.DOTALL)
    if m:
        inner = m[2].strip()
        if not inner:
            raise ValueError(f"Syntax error: '{m[1]}()' needs at least one argument")
        return (m[1],) + tuple(parse(a) for a in split_top(inner))
    if "(" in s or ")" in s:
        raise ValueError(f"Syntax error near parentheses in: {s!r}")
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", s):
        return s
    raise ValueError(f"Syntax error: cannot parse {s!r}")


def load():
    """Compile BORDERS, DIVISIONS, COASTAL_DISTRICTS and RULES into KB clauses."""
    kb = []
    known_districts = set()
    for div, names in DIVISIONS.items():
        for d in names.split():
            known_districts.add(d)
            kb += [(("district", d), []), (("in_division", d, div), [])]

    seen_borders = set()
    for line in BORDERS.split("\n"):
        if line.strip():
            a, rest = line.split(":")
            a = a.strip()
            if a not in known_districts:
                raise ValueError(f"Unknown district in BORDERS: {a}")
            for b in rest.split():
                if b not in known_districts:
                    raise ValueError(f"Unknown neighbour in BORDERS: {b}")
                if a == b:
                    raise ValueError(f"Self-border is invalid: {a}")
                pair = frozenset((a, b))
                if pair in seen_borders:
                    raise ValueError(f"Duplicate border entry: {a} - {b}")
                seen_borders.add(pair)
                kb.append((("border", a, b), []))

    for d in COASTAL_DISTRICTS:
        if d not in known_districts:
            raise ValueError(f"Unknown coastal district: {d}")
        kb.append((("coast", d), []))

    for line in RULES.strip().split("\n"):
        if not line.strip():
            continue
        head, body = line.split(":-")
        kb.append((parse(head), [parse(g) for g in split_top(body.strip().rstrip("."))]))
    return kb


# ---------- 4. INFERENCE ENGINE (backward chaining) ----------
KB = load()
fresh = count()
KNOWN_DISTRICTS = {h[1] for h, _ in KB if h[0] == "district"}
KNOWN_DIVISIONS = set(DIVISIONS.keys())
PREDICATE_ARITIES = {}
for _head, _ in KB:
    PREDICATE_ARITIES.setdefault(_head[0], set()).add(len(_head) - 1)


def is_var(t):
    """Return True if term `t` is a logic variable (Capitalised or starts with `_`)."""
    return isinstance(t, str) and len(t) > 0 and (t[0].isupper() or t[0] == "_")


def walk(t, s):
    """Follow variable bindings in substitution dict `s` until reaching a value or unbound var."""
    while is_var(t) and t in s:
        t = s[t]
    return t


def unify(a, b, s):
    """Try to make terms `a` and `b` identical under substitution `s`.

    Returns an extended substitution dictionary on success, or None on mismatch.
    Because `s` is never mutated in place (`{**s, ...}` creates a new dict),
    backtracking automatically discards failed bindings!
    """
    a, b = walk(a, s), walk(b, s)
    if a == b:
        return s
    if is_var(a):
        return {**s, a: b}
    if is_var(b):
        return {**s, b: a}
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
        for x, y in zip(a, b):
            s = unify(x, y, s)
            if s is None:
                return None
        return s
    return None


def rename(t, n):
    """Append a fresh counter `_n` to every variable in `t`.

    This prevents variable name collisions when the same rule is used
    multiple times (or recursively) inside one proof.
    """
    if is_var(t):
        return f"{t}_{n}"
    if isinstance(t, tuple):
        return (t[0],) + tuple(rename(x, n) for x in t[1:])
    return t


def show(t, s):
    """Format term `t` with all bound variables resolved under substitution `s`."""
    t = walk(t, s)
    if isinstance(t, tuple):
        return f"{t[0]}({', '.join(show(x, s) for x in t[1:])})"
    return t


def _clause_text(head, body):
    """Format a KB clause as a readable rule or fact string."""
    h = show(head, {})
    if not body:
        return h
    return f"{h} :- {', '.join(show(g, {}) for g in body)}"


def _validate_goal(goal):
    """Check that `goal` is a valid predicate call with a known name and arity."""
    if not isinstance(goal, tuple):
        raise ValueError(f"Expected a predicate like adjacent({goal}, X), got bare term {goal!r}")
    name = goal[0]
    arity = len(goal) - 1
    if name in BUILTIN_ARITIES:
        expected = BUILTIN_ARITIES[name]
        if arity != expected:
            raise ValueError(f"Built-in '{name}/{expected}' expects {expected} argument(s), got {arity}")
        if name == "not":
            _validate_goal(goal[1])
        return
    if name not in PREDICATE_ARITIES:
        available = ", ".join(sorted(list(PREDICATE_ARITIES.keys()) + list(BUILTIN_ARITIES.keys())))
        raise ValueError(f"Unknown rule or fact '{name}/{arity}'. Available: {available}")
    if arity not in PREDICATE_ARITIES[name]:
        valid = ", ".join(f"{name}/{a}" for a in sorted(PREDICATE_ARITIES[name]))
        raise ValueError(f"Wrong number of arguments for '{name}/{arity}' (expected {valid})")


class _ProofRecorder:
    """Bounded collector for structured backward-chaining proof tree nodes."""

    def __init__(self, max_nodes=400):
        self._seq = count(1)
        self.count = 0
        self.max_nodes = max_nodes
        self.truncated = False

    def make_node(self, goal_text, kind, status="pending", clause="", note="", bindings=None):
        """Create a proof tree node, or return None if the tree cap has been reached."""
        if self.count >= self.max_nodes:
            self.truncated = True
            return None
        self.count += 1
        return {
            "id": next(self._seq),
            "goal": goal_text,
            "kind": kind,
            "status": status,
            "clause": clause,
            "note": note,
            "bindings": bindings or {},
            "children": [],
        }


def _relevant_bindings(term, s):
    """Extract user-visible variable bindings relevant to `term`."""
    vars_seen = []

    def collect(t):
        if is_var(t) and t not in vars_seen:
            vars_seen.append(t)
        elif isinstance(t, tuple):
            for x in t[1:]:
                collect(x)

    collect(term)
    out = {}
    for v in vars_seen:
        val = walk(v, s)
        if not is_var(val):
            out[v] = show(val, s)
    return out


def _attach(parent_list, node):
    if parent_list is not None and node is not None:
        parent_list.append(node)
        return node["children"]
    return None


def prove(goals, s, trace=False, depth=0, tree=None, recorder=None):
    """Backward-chaining solver.

    Starts from the leftmost goal in `goals`, finds a built-in handler or a
    KB fact/rule whose head unifies with it, proves any body subgoals first,
    and then proves the remaining `rest` goals. Yields each winning
    substitution `s`; Python's `yield` / `yield from` provides automatic
    depth-first backtracking when a branch fails or more answers are requested.
    """
    if not goals:
        yield s
        return

    goal, rest = goals[0], goals[1:]
    _validate_goal(goal)
    name = goal[0]
    goal_text = show(goal, s)

    # --- Built-in 1: neq(A, B) succeeds when both sides resolve to different values ---
    if name == "neq":
        left, right = walk(goal[1], s), walk(goal[2], s)
        ok = left != right
        node = recorder.make_node(
            goal_text,
            "builtin",
            "success" if ok else "failure",
            "neq/2",
            f"'{show(left, s)}' != '{show(right, s)}'" if ok else f"Both sides equal '{show(left, s)}'",
        ) if recorder else None
        child_list = _attach(tree, node)
        if ok:
            yield from prove(rest, s, trace, depth, child_list, recorder)
        return

    # --- Built-in 2: not(G) implements negation as failure ---
    if name == "not":
        node = recorder.make_node(goal_text, "negation", "pending", "not/1") if recorder else None
        child_list = _attach(tree, node)
        inner_proved = next(prove([goal[1]], s, False, depth + 1, child_list, recorder), None) is not None
        if inner_proved:
            if node is not None:
                node["status"] = "failure"
                node["note"] = f"Negation failed because {show(goal[1], s)} succeeded"
            return
        if node is not None:
            node["status"] = "success"
            node["note"] = f"Negation succeeded because {show(goal[1], s)} could not be proved"
        yield from prove(rest, s, trace, depth, child_list, recorder)
        return

    # --- Built-in 3: route(Start, End, Path) uses iterative deepening for shortest path ---
    if name == "route":
        x, y = walk(goal[1], s), walk(goal[2], s)
        if is_var(x) or is_var(y):
            raise ValueError("route(Start, End, Path) needs two concrete district names")
        if x not in KNOWN_DISTRICTS:
            hint = " (division name; pick bengaluru_urban, bengaluru_rural, or bengaluru_south)" if x == "bengaluru" else ""
            raise ValueError(f"Unknown district in route: '{x}'{hint}")
        if y not in KNOWN_DISTRICTS:
            hint = " (division name; pick bengaluru_urban, bengaluru_rural, or bengaluru_south)" if y == "bengaluru" else ""
            raise ValueError(f"Unknown district in route: '{y}'{hint}")

        route_node = recorder.make_node(goal_text, "route", "failure", "iterative deepening") if recorder else None
        route_children = _attach(tree, route_node)
        max_hops = len(KNOWN_DISTRICTS)

        for limit in range(max_hops):
            found = False
            depth_node = (
                recorder.make_node(
                    f"Depth limit = {limit} hop(s)",
                    "route",
                    "failure",
                    f"paths({x}, {y}, {limit})",
                )
                if recorder
                else None
            )
            depth_children = _attach(route_children, depth_node)
            attempts = 0
            for path in paths(x, y, limit, [x]):
                attempts += 1
                path_str = " -> ".join(path)
                s2 = unify(goal[3], path_str, s)
                if s2 is not None:
                    found = True
                    if depth_node is not None:
                        depth_node["status"] = "success"
                        depth_node["note"] = f"Found shortest route ({limit} hop(s)): {path_str}"
                    if route_node is not None:
                        route_node["status"] = "success"
                        route_node["note"] = f"Shortest route found at depth {limit}"
                    path_node = (
                        recorder.make_node(
                            f"Route: {path_str}",
                            "fact",
                            "success",
                            f"{limit} hop(s)",
                            bindings=_relevant_bindings(goal, s2),
                        )
                        if recorder
                        else None
                    )
                    cont_children = _attach(depth_children, path_node)
                    yield from prove(rest, s2, trace, depth, cont_children, recorder)
            if not found and depth_node is not None:
                depth_node["note"] = f"No route of length {limit} hop(s)"
            if found:
                return
        if route_node is not None and route_node["status"] != "success":
            route_node["note"] = f"No route found between {x} and {y}"
        return

    # --- Standard KB backward chaining: match goal against rule heads & facts ---
    goal_node = recorder.make_node(goal_text, "goal", "failure") if recorder else None
    goal_children = _attach(tree, goal_node)
    goal_succeeded = False
    matched_any_head = False

    for head, body in KB:
        if head[0] != name or len(head) != len(goal):
            continue
        # Rename variables in the clause so this rule application stays isolated.
        n = next(fresh)
        r_head = rename(head, n)
        s2 = unify(goal, r_head, s)
        if s2 is None:
            continue

        matched_any_head = True
        if trace:
            print("  " * depth + f"goal {goal_text}  <-  {show(r_head, s2)}"
                  + (" [rule]" if body else " [fact]"))

        clause_node = (
            recorder.make_node(
                show(r_head, s2),
                "rule" if body else "fact",
                "failure",
                _clause_text(head, body),
                bindings=_relevant_bindings(goal, s2),
            )
            if recorder
            else None
        )
        clause_children = _attach(goal_children, clause_node)
        sub = [rename(g, n) for g in body]
        sub_succeeded = False

        # First prove all subgoals of this rule's body (empty for a fact).
        for s3 in prove(sub, s2, trace, depth + 1, clause_children, recorder):
            sub_succeeded = True
            if clause_node is not None:
                clause_node["status"] = "success"
                clause_node["bindings"] = _relevant_bindings(goal, s3)
            goal_succeeded = True

            # Then continue proving the remaining goals (`rest`) in the conjunction.
            if rest:
                next_node = (
                    recorder.make_node(
                        f"Continue: {', '.join(show(g, s3) for g in rest)}",
                        "conjunction",
                        "failure",
                        note=f"With {_relevant_bindings(goal, s3)}" if _relevant_bindings(goal, s3) else "",
                    )
                    if recorder
                    else None
                )
                next_children = _attach(clause_children, next_node)
                rest_succeeded = False
                for s4 in prove(rest, s3, trace, depth, next_children, recorder):
                    rest_succeeded = True
                    if next_node is not None:
                        next_node["status"] = "success"
                    yield s4
                if not rest_succeeded and next_node is not None:
                    next_node["note"] = "Remaining goal failed; backtracking"
            else:
                yield s3

        if not sub_succeeded and clause_node is not None and body:
            clause_node["note"] = "Rule body failed; backtracking"

    if goal_node is not None:
        if goal_succeeded:
            goal_node["status"] = "success"
        elif not matched_any_head:
            goal_node["note"] = f"No matching fact or rule for {goal_text}"
        else:
            goal_node["note"] = f"All matching clauses failed for {goal_text}"


def paths(x, y, hops, seen):
    """Simple paths from x to y of exactly `hops` borders, via backward chaining."""
    if hops == 0:
        if x == y:
            yield seen
        return
    for s in prove([("adjacent", x, "Next")], {}):
        z = walk("Next", s)
        if z not in seen:
            yield from paths(z, y, hops - 1, seen + [z])


# ---------- 5. QUERY INTERFACE ----------
def _parse_and_validate_query(text):
    """Parse query text into goals and validate variable & constant names."""
    cleaned = text.strip().rstrip(".").strip()
    if not cleaned:
        raise ValueError("Query cannot be empty. Example: adjacent(mysuru, X)")
    goals = [parse(g) for g in split_top(cleaned)]
    for g in goals:
        _validate_goal(g)

    names = list(dict.fromkeys(v for v in re.findall(r"\b[A-Z]\w*", cleaned)))
    for word in re.findall(r"\b[a-z][a-z0-9_]*\b(?!\()", cleaned):
        if word not in KNOWN_DISTRICTS and word not in KNOWN_DIVISIONS:
            raise ValueError(f"Unknown district or division: '{word}'")
    return goals, names


def query(text, trace=False, limit=50):
    """Run a query string and return a list of formatted answer strings (or ['false'])."""
    goals, names = _parse_and_validate_query(text)
    answers = []
    for s in prove(goals, {}, trace):
        a = ", ".join(f"{v} = {show(v, s)}" for v in names) or "true"
        if a not in answers:
            answers.append(a)
        if not names or len(answers) >= limit:
            break
    return answers or ["false"]


def query_with_proof(text, limit=50):
    """Run a query and return answers, structured variable bindings, and a proof tree."""
    goals, names = _parse_and_validate_query(text)
    recorder = _ProofRecorder(max_nodes=450)
    root_children = []
    answers = []
    bindings_list = []

    for s in prove(goals, {}, trace=False, depth=0, tree=root_children, recorder=recorder):
        a = ", ".join(f"{v} = {show(v, s)}" for v in names) or "true"
        if a not in answers:
            answers.append(a)
            bindings_list.append({v: show(v, s) for v in names})
        if not names or len(answers) >= limit:
            break

    succeeded = bool(answers)
    root = {
        "id": 0,
        "goal": text.strip().rstrip("."),
        "kind": "query",
        "status": "success" if succeeded else "failure",
        "clause": "query",
        "note": f"{len(answers)} answer(s) found" if succeeded else "Query returned false",
        "bindings": {},
        "children": root_children,
    }
    return {
        "answers": answers or ["false"],
        "bindings": bindings_list,
        "proof_tree": root,
        "proof_node_count": recorder.count + 1,
        "proof_truncated": recorder.truncated,
    }


def metadata():
    """Return structured KB metadata for the web API and UI."""
    districts = []
    for div, names in DIVISIONS.items():
        for d in names.split():
            districts.append({
                "id": d,
                "label": DISTRICT_LABELS[d],
                "division": div,
                "coastal": d in COASTAL_DISTRICTS,
            })
    districts.sort(key=lambda item: item["label"])
    borders = [[h[1], h[2]] for h, _ in KB if h[0] == "border"]
    uncertain = [
        {"a": a, "b": b, "note": note} for a, b, note in UNCERTAIN_BORDERS
    ]
    return {
        "districts": districts,
        "divisions": sorted(DIVISIONS.keys()),
        "coastal": list(COASTAL_DISTRICTS),
        "borders": borders,
        "uncertain_borders": uncertain,
    }


def main():
    print(
        "Karnataka query engine. Examples:\n"
        "  adjacent(shivamogga, X)\n"
        "  route(bidar, chamarajanagar, P)\n"
        "  trace two_hops(udupi, hassan)\n"
        "  adjacent(hassan, X), coastal_district(X)\n"
        "Type quit to exit."
    )
    while True:
        try:
            line = input("?- ").strip()
            if line in ("quit", "exit"):
                break
            if not line:
                continue
            trace = line.startswith("trace ")
            for a in query(line[6:] if trace else line, trace):
                print("  ", a)
        except (EOFError, KeyboardInterrupt):
            break
        except ValueError as e:
            print("  error:", e)


if __name__ == "__main__":
    main()
