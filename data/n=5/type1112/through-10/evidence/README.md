# Evidence for PROOF.md

Run `python3 scripts/verify_database.py --stage through10` from the repository root. The independent checker recomputes graph vectors, checks every pair of records and enumerates the coefficient rays anew.

Conventions: coordinates, colours and terminals count from 0. A digit string is a scalar map on the full product of the input block sets, in lexicographic order. A permutation number *p* counts the 120 terminal permutations in lexicographic order; coordinate *r* of the transported normal is coordinate `S5[p][r]` of the old one (`S5` in `check.py`). Terminals are vertices 0 to 4, internal vertices follow. The `.xz` files hold one JSON value per line.

| File | One record |
|---|---|
| `graphs.json` | the seven graphs G1 to G7 of PROOF.md: number of internal vertices, edges `[u, v, weight]` |
| `tables-57.jsonl` | one vertex of the polyhedron in step 1: `d`, `z`, the place `z_at` of z, the other `masses`, and `maps` `[partition, weight, digits]` with common denominator `den`, on the 15 records (terminal, block of AB:C:DE) |
| `triples.json.xz` | a list of 216 summands `[number, normal, input partitions, maps]`, then for each of the 571 strict rays `[ray, [[summand, permutation, numerator, denominator], ...]]` |
| `sparse-graphs.xz` | edge list of one of 273 graphs |
| `sparse-rows.xz` | `[graph, permutation]`, one of 719 necessary inequalities |
| `sparse-sections.xz` | `[six separating partitions, inequalities used]`, one of 22,680 cones |
| `sparse-images.xz` | `[partition, digits]`, one scalar map |
| `sparse-atoms.xz` | `[inputs, input weights, [map, weight, map, weight, ...]]`, one of 22,592 valid inequalities; the maps determine its right-hand side |
| `sparse-splits.xz` | `[ray, n, [atom, permutation, weight, ...]]`: n times the ray equals the weighted sum; rays are numbered in sorted order |
| [cones.cpp](../../../../../scripts/through10/cones.cpp) | independent ray enumeration |
| `SWEEPS.md` | the hand proof used in step 3 |

Two points of care. Of the 22,592 inequalities, 1,088 have an input of weight 0; this only enlarges the domain of the maps. The choice of the graphs, and of the inequalities used in each cone, needs no justification: they are necessary conditions, and every ray that survives them is dealt with.
