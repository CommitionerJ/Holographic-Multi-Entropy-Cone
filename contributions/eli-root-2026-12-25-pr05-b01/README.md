# 1,199 new HMEC5 facet orbits in 13 bundles

The bundles `eli-root-2026-12-25-pr05-b01` to `b13` certify 1,199 facet orbits of the five-label holographic multi-entropy cone (purifier included) that are not in v0.4.0: 809 with three left-hand terms, 378 with four left-hand terms and 12 with five left-hand terms. All are Bell balanced. Nothing is claimed about completeness.

| Bundle | Facets | Left-hand terms | Right-hand terms | Scalar maps | Included graphs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `eli-root-2026-12-25-pr05-b01` | 100 | 3 | 8 to 11 | 3,196 | 234 |
| `eli-root-2026-12-25-pr05-b02` | 100 | 3 | 11 to 12 | 3,410 | 133 |
| `eli-root-2026-12-25-pr05-b03` | 100 | 3 | 12 | 4,078 | 119 |
| `eli-root-2026-12-25-pr05-b04` | 100 | 3 | 12 | 3,940 | 70 |
| `eli-root-2026-12-25-pr05-b05` | 100 | 3 | 12 to 13 | 4,328 | 69 |
| `eli-root-2026-12-25-pr05-b06` | 100 | 3 | 13 to 14 | 4,863 | 64 |
| `eli-root-2026-12-25-pr05-b07` | 100 | 3 | 14 | 5,137 | 60 |
| `eli-root-2026-12-25-pr05-b08` | 100 | 3 | 14 to 17 | 4,818 | 72 |
| `eli-root-2026-12-25-pr05-b09` | 9 | 3 | 17 to 18 | 546 | 6 |
| `eli-root-2026-12-25-pr05-b10` | 100 | 4 | 7 to 11 | 5,350 | 168 |
| `eli-root-2026-12-25-pr05-b11` | 100 | 4 | 11 to 12 | 6,379 | 155 |
| `eli-root-2026-12-25-pr05-b12` | 100 | 4 | 12 to 14 | 6,823 | 137 |
| `eli-root-2026-12-25-pr05-b13` | 90 | 4 to 5 | 7 to 17 | 7,159 | 82 |

Each facet comes with

- **a proof that it is valid:** weighted rational multicontraction maps on the full product domain;
- **a proof that it is a facet:** 50 graphs that saturate it, with linearly independent vectors, and one graph with positive slack.

The certificates cite 4,004 graphs: 2,635 from the released pool, by ID, and 1,369 that are in the bundles. 1,219 of the 1,369 are relabelled copies, up to scale, of released graphs or rays (compared by cut vector), and 150 are new up to relabelling. The copies are included because the released pool has no ID for those labellings. Each graph is stored once, in the first bundle that uses it, so the bundles of this PR belong together. 3 of these inequalities are already in `ray-hmeis` as valid inequalities, but not in the facet list. The provenance of their bundles names them.

AI systems found these facets, made the certificates and ran the checks, under the direction of Eli Root. No human expert has reviewed the certificates.
