# Type1112: completeness through eleven distinct RHS terms

In the five-label nonnegative weighted graph model, fix the two strictly
positive terms to be $S^5$ and $S^4(C:D:E:AB)$ by relabeling. Impose all ten
Bell equations. Count the **distinct negative coordinates** after combining
and cancelling terms, not the sum of their coefficients or the number of
scalar maps. Up to positive scaling and terminal permutations, there are
**exactly 1,922 facet orbits** with at most eleven such coordinates,
representing 222,930 labeled facets.

| Distinct RHS terms | In v0.2.0 | Added in v0.3.0 | Total |
| --- | ---: | ---: | ---: |
| At most 10 | 371 | 0 | 371 |
| Exactly 11 | 1,169 | 382 | 1,551 |
| **At most 11** | **1,540** | **382** | **1,922** |

## Eleven-term extension

The [proof and replay format](../data/n=5/type1112/through-11/PROOF.md)
use Eli Root's support argument and an independently reconstructed graph
bank, integer sweep and decomposition ledger. The [driver](../scripts/verify_through11.py)
recomputes 18,727 test rows and the [enumerator](../scripts/through11/dd11.cpp)
visits 201,024 sections. The 645,446 strict directions include 99,223
verified in the earlier sweep and 39,312 additional short directions
whose global validity must also be checked.

Of 506,911 directions at exactly eleven terms, 502,234 are excluded by
direct splits, 3,052 by three-input splits and 74 by two-sided rotations.
All 1,551 remaining directions match certified facets. These are **181,050**
labeled facets. No result above eleven terms follows from this theorem.
List them with `python3 scripts/hmec.py list --family type1112 --rhs-exact 11 --limit 1551`.

## The ten-term base case

| Distinct RHS terms | Previously listed | Added | Total |
| --- | ---: | ---: | ---: |
| 0 through 6 | 0 | 0 | 0 |
| 7 | 1 | 0 | 1 |
| 8 | 8 | 0 | 8 |
| 9 | 33 | 19 | 52 |
| 10 | 117 | 193 | 310 |
| **All** | **159** | **212** | **371** |

These are 41,880 labeled facets. The 212 are included in the 11,943 v0.2.0
orbits. Repairs to graph bases do not create new inequalities. No upper
bound on the number of longer facets follows from this result.

### How the ten-term bounds meet

The [submitted proof](../data/n=5/type1112/through-10/PROOF.md) and its
[sweep argument](../data/n=5/type1112/through-10/evidence/SWEEPS.md) give
the mathematical reductions. The database supplies an independent
[replay](../scripts/verify_through10.py) of the finite calculations. The
[371-row list](../data/n=5/type1112/through-10/list-371.csv) is checked against
the main facet catalogue by ID, normal orbit, support counts, formula and
provenance. It is **not** the input set of directions to enumerate.

1. Among the RHS partitions, let $m$ count those joining A and B, and $k$
   those separating them. The structural argument excludes $m<4$ for any
   facet of this type, even without the ten-term cap. The replay checks
   the graph identities, 27 vertices, 57 tables with 414 scalar maps, eight
   patterns and the exceptional cases (542 and 29 nontrivial splits).
2. Thus $k\le6$ within the stated cap. By the extension argument every
   qualifying separating support is contained in an admissible six-element
   support. Test all 1,947,792 six-subsets of the 36 separating coordinates
   modulo the 12 permutations preserving the pair. The necessary equations
   and graph bounds leave 22,680 sections. Their 719 relabeled cut vectors
   come from 273 graphs. The sections are **outer** coefficient cones:
   these finite graph tests alone would not prove validity.
3. The [integer enumerator](../scripts/through10/cones.cpp) adds the
   equations and cuts in nonnegative magnitudes with slack coordinates.
   Extreme rays of a nonnegative kernel have minimal support: a second
   independent kernel direction on that support permits two-sided motion,
   and a proper nonzero sub-support permits subtraction. On a new zero
   slice, existing zero rows and positive combinations of opposite-sign
   rows generate the slice. Retain minimal supports, not a numerical
   adjacency estimate. Positive combinations cannot cancel a magnitude,
   so a discarded support with more than ten RHS coordinates can never
   generate or suppress a qualifying smaller support.
4. One-input directions are valid by coarsening and Bell balance. For the
   99,223 distinct strict coefficient directions the replay checks 98,852
   nonparallel positive splits using 22,592 auxiliary inequalities with
   full-product validity maps. The other 371 match the list exactly. These
   are coefficient directions, **not** entries in the primal extreme-ray
   catalogue.
5. The facet checker validates each survivor on the full product and proves
   rank 50 with exact tight graph vectors plus a positive-slack graph in
   dimension 51. Conversely, any putative short facet decomposes in its
   section into rays supported within its own support. All such summands
   have now been proved valid. A nonparallel split would force every tight
   graph to satisfy two independent equations. A facet must therefore be
   parallel to a survivor. This argument allows real coefficients.

## Reproduction and scope

Run `python3 scripts/verify_database.py --stage through11` in the repository
root, or run the default full replay. The `through10` stage stops after
the base case. Use Python 3.11+, NumPy and a C++17
compiler with 128-bit integer support. The [full receipt](../audit/VERIFY_ALL.json)
contains `type1112_through10` and `type1112_through11` with input and checker hashes, stage counts
and the digest of the enumerated normals. [Import evidence](../audit/TYPE1112_IMPORT.json)
binds the original external submission and the repaired prefixes. No original
ZIP, external research directory or solver is required to replay.

This is a computer-assisted proof with the hand arguments linked above,
not a proof-assistant formalization. It does not assert completeness of
unrestricted type1112, all HMEC5 facets or the graph extreme rays.
