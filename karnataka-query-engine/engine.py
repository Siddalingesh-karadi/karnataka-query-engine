"""Query engine over a map of Karnataka districts using backward chaining.
Terms: lowercase = constant, Capitalised = variable."""
import re, sys
from itertools import count

# ---------- 1. KNOWLEDGE BASE: the map (each border listed once) ----------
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

# ---------- 3. PARSER ----------
def split_top(s):
    parts, depth, cur = [], 0, ""
    for ch in s:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            parts.append(cur); cur = ""
        else:
            cur += ch
    return parts + [cur]

def parse(s):
    s = s.strip().rstrip(".")
    m = re.fullmatch(r"(\w+)\((.*)\)", s)
    if m:
        return (m[1],) + tuple(parse(a) for a in split_top(m[2]))
    if not re.fullmatch(r"\w+", s):
        raise ValueError(f"cannot parse: {s!r}")
    return s

def load():
    kb = []
    for line in BORDERS.split("\n"):
        if line:
            a, rest = line.split(":")
            kb += [(("border", a, b), []) for b in rest.split()]
    for div, names in DIVISIONS.items():
        for d in names.split():
            kb += [(("district", d), []), (("in_division", d, div), [])]
    for d in ("uttara_kannada", "udupi", "dakshina_kannada"):
        kb.append((("coast", d), []))
    for line in RULES.strip().split("\n"):
        head, body = line.split(":-")
        kb.append((parse(head), [parse(g) for g in split_top(body.strip().rstrip("."))]))
    return kb

# ---------- 4. INFERENCE ENGINE (backward chaining) ----------
KB, fresh = load(), count()

def is_var(t):
    return isinstance(t, str) and (t[0].isupper() or t[0] == "_")

def walk(t, s):
    while is_var(t) and t in s:
        t = s[t]
    return t

def unify(a, b, s):
    a, b = walk(a, s), walk(b, s)
    if a == b: return s
    if is_var(a): return {**s, a: b}
    if is_var(b): return {**s, b: a}
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b):
        for x, y in zip(a, b):
            s = unify(x, y, s)
            if s is None: return None
        return s
    return None

def rename(t, n):
    if is_var(t): return f"{t}_{n}"
    if isinstance(t, tuple): return (t[0],) + tuple(rename(x, n) for x in t[1:])
    return t

def show(t, s):
    t = walk(t, s)
    if isinstance(t, tuple):
        return f"{t[0]}({', '.join(show(x, s) for x in t[1:])})"
    return t

def prove(goals, s, trace=False, depth=0):
    """Start from the goal, find rules that conclude it, then prove their bodies."""
    if not goals:
        yield s
        return
    goal, rest = goals[0], goals[1:]
    name = goal[0]
    if name == "neq":                      # built-in: both sides must differ
        if walk(goal[1], s) != walk(goal[2], s):
            yield from prove(rest, s, trace, depth)
        return
    if name == "not":                      # negation as failure
        if next(prove([goal[1]], s), None) is None:
            yield from prove(rest, s, trace, depth)
        return
    if name == "route":                    # iterative deepening: shortest first
        x, y = walk(goal[1], s), walk(goal[2], s)
        if is_var(x) or is_var(y):
            raise ValueError("route needs two district names")
        for limit in range(13):
            found = False
            for path in paths(x, y, limit, [x]):
                s2 = unify(goal[3], " -> ".join(path), s)
                if s2 is not None:
                    found = True
                    yield from prove(rest, s2, trace, depth)
            if found: return
        return
    if not any(h[0] == name and len(h) == len(goal) for h, _ in KB):
        raise ValueError(f"unknown predicate: {name}/{len(goal) - 1}")
    for head, body in KB:
        if head[0] != name or len(head) != len(goal): continue
        n = next(fresh)
        s2 = unify(goal, rename(head, n), s)
        if s2 is None: continue
        if trace:
            print("  " * depth + f"goal {show(goal, s)}  <-  {show(rename(head, n), s2)}"
                  + (" [rule]" if body else " [fact]"))
        sub = [rename(g, n) for g in body]
        for s3 in prove(sub, s2, trace, depth + 1):
            yield from prove(rest, s3, trace, depth)

def paths(x, y, hops, seen):
    """Simple paths from x to y of exactly `hops` borders, via backward chaining."""
    if hops == 0:
        if x == y: yield seen
        return
    for s in prove([("adjacent", x, "Next")], {}):
        z = walk("Next", s)
        if z not in seen:
            yield from paths(z, y, hops - 1, seen + [z])

# ---------- 5. QUERY INTERFACE ----------
def query(text, trace=False, limit=50):
    goals = [parse(g) for g in split_top(text.strip().rstrip("."))]
    names = list(dict.fromkeys(v for v in re.findall(r"\b[A-Z]\w*", text)))
    known = {h[1] for h, _ in KB if h[0] == "district"}
    for word in re.findall(r"\b[a-z]\w*\b(?!\()", text):
        if word not in known and word not in DIVISIONS:
            raise ValueError(f"unknown name: {word}")
    answers = []
    for s in prove(goals, {}, trace):
        a = ", ".join(f"{v} = {show(v, s)}" for v in names) or "true"
        if a not in answers: answers.append(a)
        if not names or len(answers) >= limit: break
    return answers or ["false"]

def main():
    print("Karnataka query engine. Examples:\n  adjacent(shivamogga, X)\n"
          "  route(bidar, chamarajanagar, P)\n  trace two_hops(udupi, hassan)\n"
          "  adjacent(hassan, X), coastal_district(X)\nType quit to exit.")
    while True:
        try:
            line = input("?- ").strip()
            if line in ("quit", "exit"): break
            if not line: continue
            trace = line.startswith("trace ")
            for a in query(line[6:] if trace else line, trace):
                print("  ", a)
        except (EOFError, KeyboardInterrupt):
            break
        except ValueError as e:
            print("  error:", e)

if __name__ == "__main__":
    main()
