# Query Engine over a Map of Karnataka Districts using Backward Chaining

## 1. Problem
Answer questions about district borders by inference from facts and rules, not stored answers.

## 2. Objectives
Represent the map as a knowledge base, implement backward chaining, and offer command-line and web interfaces.

## 3. Architecture
    User -> CLI or web page -> parser -> inference engine <-> knowledge base

## 4. Knowledge representation
- Facts: border, district, in_division, coast
- Rules: adjacent, same_division, common_neighbour, two_hops, inter_division_border, landlocked, coastal_district

## 5. Algorithm
1. Take the first goal.
2. Find a fact or rule whose head unifies with it.
3. Replace the goal with that rule's body and prove each subgoal.
4. On failure, backtrack and try the next choice.

`route` uses iterative deepening over simple paths, so the first path found is shortest.
`not` is negation as failure.

## 6. Worked example
Query: `adjacent(hassan, X), coastal_district(X)`.
The engine tries neighbours of Hassan one by one until `coast(X)` can be proved: X = dakshina_kannada.

## 7. Testing
Six unit tests: district count, symmetry, false goals, conjunction, shortest route, unknown names.

## 8. Limitations
Border data was entered by hand with AI help and should be verified against an official map.
The web map is schematic. Only the listed predicates are supported.

## 9. Future scope
Taluks, distances in km, natural-language queries, a geographic map.

## 10. AI use
Built with AI assistance (Claude).
