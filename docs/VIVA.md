# Viva Questions and Answers

1. **What is backward chaining?**
   Backward chaining is a goal-driven reasoning strategy. Instead of generating all possible consequences from facts upfront (forward chaining), it starts from the user's query (goal), looks for rules whose head matches the goal, and recursively works backward to prove the rule's body subgoals until known facts are reached.

2. **Where is backward chaining implemented in this project?**
   In the `prove(goals, s, ...)` generator function in `engine.py`.

3. **How does unification work?**
   `unify(a, b, s)` walks both terms through the current substitution dictionary `s`, checks structural equality, binds variables to values if compatible, and recursively unifies compound predicate arguments. Because it returns a new dictionary `{**s, var: val}` instead of mutating `s` in place, failed branches leave earlier bindings untouched.

4. **Why is variable renaming necessary?**
   If a rule like `adjacent(X, Y) :- border(X, Y)` or `two_hops(X, Y)` is used multiple times inside one proof, its local variables (`X`, `Y`, `Z`) would clash with variables of the same name in the query or another rule invocation. `rename(term, n)` appends a fresh counter (`_0`, `_1`, ...) to every variable in each clause invocation.

5. **How is backtracking implemented without an explicit stack?**
   Using Python generators (`yield` and `yield from`). Each recursive call to `prove` pauses at a choice point and yields a substitution. If a later goal fails—or if the caller asks for more answers—execution resumes at the most recent generator loop and tries the next matching fact or rule.

6. **Why can't we store `border(X, Y)` once and write `adjacent(X, Y) :- adjacent(Y, X)`?**
   Because `adjacent(X, Y) :- adjacent(Y, X)` is left/mutually recursive with no shrinking argument: backward chaining would bounce endlessly between `adjacent(a, b)` and `adjacent(b, a)` until hitting Python's recursion limit. Instead, we write two non-recursive base clauses: `adjacent(X, Y) :- border(X, Y)` and `adjacent(X, Y) :- border(Y, X)`.

7. **How does `not(Goal)` work in this engine?**
   It implements **negation as failure** (closed-world assumption): `not(G)` succeeds if and only if `prove([G], s)` yields zero solutions. For example, `landlocked(X)` succeeds when `district(X)` holds and `coast(X)` cannot be proved.

8. **Why does `route(Start, End, P)` guarantee a shortest route with no cycles?**
   `route` uses **iterative deepening** (`limit = 0, 1, 2, ...` hops). It tries all simple paths of length `0`, then `1`, then `2`, stopping at the first depth that reaches `End`. The `seen` list (`if z not in seen`) prevents revisiting any district, avoiding cycles.

9. **What does the proof tree show that plain answers do not?**
   The proof tree shows the full search trace—both **succeeded** branches that produced answers and **failed** branches where backward chaining hit dead ends and backtracked (e.g., trying `mandya` and `mysuru` before finding `dakshina_kannada` for `adjacent(hassan, X), coastal_district(X)`).

10. **What is the difference between the two map views?**
    **District Map** renders real district boundary polygons and centroids sourced from OpenStreetMap contributors (ODbL) and bundled offline in `web/karnataka_districts.json`. **Network** renders a schematic topological graph where positions are approximate so every border edge can be inspected clearly.
