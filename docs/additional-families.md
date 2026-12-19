# Additional Families and Evidence

The additional import contributes 10,979 orbit representatives after deduplication
under all 120 terminal permutations and positive rescaling against the three
existing families and between source catalogues. Coefficient signs are never
reversed. No new facet search or change to a research worker was performed.

## Family Definitions

**Type1112** has exactly two positive normal coefficients: the fully resolved
coordinate `S^5` and a four-block partition with block sizes 1+1+1+2, such as
`S^{4}(C:D:E:AB)`. Remaining coefficients are nonpositive. All ten Bell-balance
conditions hold. This release contains 4,144 source-accepted orbit representatives.

**Others** contains Bell-balanced facet normals outside single-Q, type32,
type221, and strict type1112. It contains 6,835 orbit representatives, including
multi-positive ridge-rotation results and the historical R2F001 facet. It is not
a sign-family completeness theorem or an extreme-ray collection.

No completeness claim is made for either new collection. The three earlier
completeness statements remain unchanged.

## Evidence States

`PORTABLE_RANK50_CERTIFICATE` means an exact full-product rational
multicontraction map and 50 independent saturated graph vectors are included,
together with a graph having positive slack. The repository verifier recomputes
all graph cuts and the nonzero modular minor. There are 3,869 such type1112
records and 6,835 such others records, in addition to all 50,364 original records.

`SOURCE_ACCEPTED_THEOREM_NOT_REPLAYED` applies to 275 type1112 records. The source
project classified these as facets using support-rigidity or related structural
proofs. The present export checks their maps and the exact graph bases actually
available, but does not independently validate the historical theorem machinery.
The graph ranks are lower bounds only, not upper bounds or nonfacet conclusions.
These records must not be advertised as fresh rank-50 certificates.

Their primary historical proof objects are in
`data/n=5/type1112/historical-certificates.json` and its shards. Original source
hashes are retained; local workspace prefixes in the embedded objects are
replaced by `$SOURCE_ROOT`. Dependency references do not imply that the full
historical proof environment is bundled. A separate theorem audit or complete
rank-50 graph certificate is required to remove this qualification.

## Portable Graph Realizations

Each family has `graph-realizations.json`, identifying the graph IDs required by
its rank records. The explicit edge lists and full 51-coordinate vectors are in
the shared `data/n=5/graphs.json` collection. `show --certificates` resolves these
references into one self-contained JSON response. Sharing avoids storing the
same model tens of thousands of times. Only independent saturated rows and,
for complete certificates, one positive-slack witness are retained per record.

The portable pool has 4,328 distinct graph models. Graph coordinates are not
asserted to be extreme rays. A terminal permutation is applied consistently to
the normal, partition coordinates, maps, and graph labels; the source ID remains
available for provenance.

## Sources

The read-only import uses the accepted records of `HMEC5_RIDGE_ROTATION_20261013`,
`HMEC5_1112_COMPLETE_ENUM_20261002`, and `HMEC5_1112_CONTINUOUS_20261009`, including
the version-34 general facet catalogue and the portable R2F001 certificate.
Compact input hashes and duplicate bindings are in `audit/ADDITIONAL_IMPORT.json`.
No source files were deleted or rewritten, and no running research process was
paused or restarted.
