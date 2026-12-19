# Scope and Completeness

## Three Complete Families

The project establishes complete classifications of Bell-balanced HMEC5 facets
in the following sign families, up to terminal permutations and positive rescaling.
Here Q denotes the fully resolved five-block partition, not a new coordinate.

1. **Single-Q:** the only positive normal entry is at Q; all other entries are
   nonpositive. There are 702 facet orbits.
2. **Type32:** the positive entries are at Q and a two-block partition of sizes
   3+2. The fixed representative is `ABC:DE`, whose coordinate is written `S_{DE}`.
   Both LHS coefficients are strictly positive; the remaining entries are
   nonpositive. There are 23 facet orbits.
3. **Type221:** the positive entries are at Q and a three-block partition of sizes
   2+2+1. The fixed representative is `AB:CD:E`, written `S^{3}(E:AB:CD)`.
   Both LHS coefficients are strictly positive; the remaining entries are
   nonpositive. There are 49,639 facet orbits.

Boundary cases with a zero second LHS coefficient belong to the single-Q family,
not a second copy in a strict two-positive family. All three families impose the
ten exact Bell-balance equations. Completeness is not restricted to an empirical
finite graph pool. The classification and its mathematical/computational proof
will be presented in the forthcoming paper.

## Computational Evidence and Qualifications

Type32 has five additional coefficient constraints, together with Bell balance
and coefficient nonnegativity. Its exact coefficient enumeration and completed
facet/nonfacet classification reported 52,152 candidate orbits: 23 facets
(13 previously known and 10 new) and 52,129 nonfacets, with zero unknowns.
The historical independent replay and enumeration receipts are preserved.

Type221 has ninety-one additional coefficient constraints. The accepted theorem
`O91 = P_graph` states that these constraints are sufficient for the fixed
Bell-balanced Q+AB:CD:E coefficient model for all finite nonnegative-weight
graphs, under the project's computational standard A. The completed covered-bank
classification reports 4,210,680 valid representatives: 49,639 facets
(49,478 new and 161 previously known) and 4,161,041 nonfacets, with zero unknowns.
The separate enumeration coverage and closure assumptions are retained; the
classification count alone is not used as a proof of enumeration completeness.

Standard A means a reviewed fixed exact engine and content-bound certificate
checks. The historical record explicitly sets
`exact_coefficient_vertex_count_independently_certified=false` and
`formal_proof=false`. Those qualifications remain in this release. There is no
claim of a new engine-independent enumeration or proof-assistant formalization.

The single-Q 702 classification is imported from the completed earlier project.
Its facet graphs and maps are included and replayable. The source's separate
full completeness audit files were not all locally resident at import time, so
this compact release does not pretend to independently replay that enumeration.

## What This Repository Rechecks

Every original three-family facet has a global-validity multicontraction certificate and fifty
saturated, independent graph vectors in the full 51-coordinate space. A graph
with positive slack establishes the extra ambient dimension. These finite
certificates recheck **individual facethood**, independently of the completeness
claim. They do not, by themselves, exclude undiscovered facets of other types.

The added type1112 and others collections have no completeness claim. Of their
10,979 source-accepted records, 10,704 have the same portable rank-50 evidence.
The remaining 275 type1112 records retain historical structural theorem proofs
that this export has not independently replayed. See [evidence states](additional-families.md).

The historical receipts support the completeness statements but are not a
replacement for the full enumeration streams and millions of nonfacet proofs.
Those large research artifacts are not included in the core Git repository.
The forthcoming paper and any separately published archival proof bundle should
make the full completeness argument and reproducibility scope explicit.

No extreme-ray completeness, unrestricted HMEC5 facet completeness, or
restricted-topology graph-geometry theorem is asserted. The physical
interpretation uses the graph-geometry dictionary and conventions of the
[HMEC paper](https://doi.org/10.1007/JHEP09(2026)253).
