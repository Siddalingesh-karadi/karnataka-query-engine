# Viva questions
**What is backward chaining?** Reasoning from the goal back to known facts.
**Where is it in the code?** The `prove` function in engine.py.
**What is unification?** Finding variable values that make two terms match (`unify`).
**What is backtracking?** Returning to an earlier choice and trying another; Python generators do this here.
**Why rename variables?** So each use of a rule has its own variables.
**Why not write adjacent(X,Y) :- adjacent(Y,X)?** It would recurse forever.
**Why is the first route shortest?** Lengths are tried in increasing order.
