# Additional Families and Evidence

## Type1112

There are **16,469** certified orbits. The only positive coordinates are
`S^5` and a four-block partition with block sizes 1+1+1+2, represented by
`S^{4}(C:D:E:AB)`. All ten Bell equations hold. There is a
[complete classification through eleven distinct RHS terms](type1112-proof.md);
there is no unrestricted completeness claim.

The original 4,144 records include 3,869 complete graph bases and 275 that
initially had only a lower bound on rank. The latter comprised 217 at 49,
37 at 48, 14 at 47 and 7 at 46. These 275 are now supported by **new rank-50
certificates**. Their original normals, source IDs and contraction maps
are unchanged. The v0.2.0 tag retains their ordered basis prefixes. The archival
[structural proofs](../data/n=5/type1112/historical-certificates.json) are
retained for provenance and are not required as proof of facethood.

The v0.2.0 release added 11,943 records to the 4,144 at commit `d6927c8`.
The two submission folders supplied 534 and 41 graph models, with 37 shared,
for a net 538. The migration checks content IDs and equality before deduplication.
[Import receipt](../audit/TYPE1112_IMPORT.json) records source hashes and
prefix checksums. Novelty here means absence from this baseline modulo
positive scaling and all terminal permutations, not a priority claim.
The v0.3.0 extension adds 382 more records, all with seven separating
terms and four merged terms. Of these, 373 have all-ray bases and nine
require one ordinary graph each.

## Others

The 6,835 orbits in `others` are Bell-balanced normals outside the four
named classes. They include multi-positive ridge-rotation results and the
historical R2F001 facet. All have portable proofs. Completeness is open.

## Sources and verification

The earlier records came from `HMEC5_RIDGE_ROTATION_20261013`,
`HMEC5_1112_COMPLETE_ENUM_20261002` and `HMEC5_1112_CONTINUOUS_20261009`.
[ADDITIONAL_IMPORT.json](../audit/ADDITIONAL_IMPORT.json) is an earlier-stage
receipt, not the current census. The v0.2.0 contribution was supplied in
`HMEC5-type1112-ER-12.21.zip`. The [v0.3.0 delta](../audit/V03_IMPORT.json)
uses `HMEC5-type1112-eleven.zip` and `HMEC5-new-rays-combined.zip`.
See the [source note](../LICENSE_STATUS.md).

All five families use [ray-first references](data-format.md#graphs-and-ranks).
The current pool contains 5,235 ray instances and 226 fallback graphs.
A graph need not be extremal to prove a facet. The new independent bases
need not span the face using the same vectors as before.
The [full replay](../audit/VERIFY_ALL.json) checks maps,
graph cuts, exact ranks, and the bounded type1112 proof.
