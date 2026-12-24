# Certified HMEC5 Extreme Rays

There are **28,471 distinct S5 orbits** (3,283,623 labeled rays) in this
snapshot. This is a certified lower bound for the five-label graph cone,
not a completeness or graph-minimality claim. All coordinates use the same
[51 partitions](../data/n=5/coordinates.json) as the facet records.

## Read a certificate

```bash
python3 scripts/hmec.py rays --limit 5
python3 scripts/hmec.py rays --model non_simple_tree --limit 5
python3 scripts/hmec.py ray 3b9573c6fb4c53c64ef8 --certificates
python3 scripts/hmec.py ray ER001 --certificates
python3 scripts/hmec.py show 999b0386b8bc03d59dea --certificates
python3 scripts/verify_database.py --stage rays
```

The first ray ID is the Bell orbit. `ER001` is a historical loop alias.
The `ray` command expands the graph and fifty signed integer normals, their
LaTeX expressions and their actual terminal-pinned multicontraction maps,
**in the same frame**. The last facet example can use ray references for
all fifty independent witnesses and the outside witness.

## What was merged

| Disjoint source | Orbits | Labeled rays |
| --- | ---: | ---: |
| F385 and F702 | 5,473 | 606,266 |
| F385 only | 788 | 89,057 |
| F702 only | 7,415 | 869,760 |
| Additional facet-pool directions certified here | 33 | 3,390 |
| `corner_search_2026_12` | 12,926 | 1,498,760 |
| `graph_cut_audit` | 842 | 98,850 |
| `HMEC5_cut_search` | 415 | 49,140 |
| `last_rays_2026_12` | 579 | 68,400 |
| Total | 28,471 | 3,283,623 |

The previous 6,261 and 12,888 orbit registries have a union of 13,676.
Their incompatible normal indices were **not** concatenated. The importer
recomputes costs, moves the graphs to the canonical frame and selects fresh
independent HMEIs. The pre-migration facet pool contributed 1,433 directions, of which 114
were already in that union. Of the other 1,319, 33 passed the full proof
test. The remaining 1,286 are **unclassified by this test**, not certified
non-extreme. No outer-cone candidate is included merely because it passed
a finite sample test.

The optional `simple_tree_set` records the 230 historical T52 orbits and
88 T53-only orbits. These 318 include the 52 star orbits (`star: true`).
Historical `f385_id` aliases are retained when available. All 101 loop
orbits from the earlier tree/loop expansion are identified by `loop_id`;
these tags overlap the rows above and are **not** extra rays.

| Stored realization (`model`) | Orbits |
| --- | ---: |
| `bell`, direct terminal edge | 1 |
| `simple_tree`, other simple trees | 317 |
| `non_simple_tree`, tree with repeated terminal colors | 22,922 |
| `bulk_cycle`, cycle among internal vertices | 5,231 |

The model describes **one witness**, not a necessary topology. For tree
classification split repeated copies of a terminal into leaves of the same
color. Merging them preserves the cut cost since they have identical fixed
labels in every partition. A cycle through such an identified terminal
need not be a bulk cycle. A model with a bulk cycle may have a different
tree realization. Zero edges and isolated internal vertices are unnecessary.

## Storage and references

Following the representative and aligned-graph layout of the
[HEC database](https://github.com/SergioHC95/Holographic-Entropy-Cone),
the four gzip JSONL collections use zero-based indices, up to 1,000 rows
per shard and a 16 MiB cap. Their indices include compressed and uncompressed
hashes. The combined size of the four indices and their shards is 4,036,873
bytes, excluding pre-existing facet maps, code and audit receipts.

- [rays.json](../data/n=5/rays.json): one primitive `vector`, orbit size,
  provenance, `graph_record` and 50 `hmeis` codes. The content ID is the
  historical first 20 hex digits of SHA-256 of the comma-joined decimal
  canonical vector, no whitespace. For **canonicalization and the ID only**,
  sort coordinates by block count then restricted-growth string and minimize
  lexicographically over all 120 permutations after division by the gcd.
  The **published vector** is in database lexicographic RGS order.
- [ray-graphs.json](../data/n=5/ray-graphs.json): the same row number and
  ray ID. Each `[u,v,w]` has weight `w/edge_weight_denominator`. Division by
  a common positive scale makes the realized vector exactly primitive.
  The verifier compares integer cut numerators to the vector times that
  denominator; it does not round normalized edge weights.
- [ray-hmeis.json](../data/n=5/ray-hmeis.json): 2,391 shared seeds. Of these,
  1,665 reference a normal and proof in the existing facet/map collections,
  and 726 include their own full-product maps. A supporting inequality is
  counted as a facet only with a separate facet certificate. No historical theorem about
  facethood is needed to verify a seed's **validity**. For a support code
  `t` use `seed, k = divmod(t, 120)`. The 1,423,550 reference slots use
  8,496 distinct codes. Only selected seeds are stored.
- [graph-ray-links.json](../data/n=5/graph-ray-links.json): keyed by original
  `G-` graph ID, with `ray_record`, `ray_id`, `permutation` and `scale`.
  A linked facet witness is exactly `scale` times the relabeled primitive ray
  **as a vector**, not necessarily as an edge list. Scales are positive
  integers because original witnesses have integral coordinates.

In both uses `k` is the zero-based lexicographic permutation of `(0,1,2,3,4)`.
Move vertex `i` to `perm[i]`. To read a vector or a normal at partition `p`
after relabeling, look up the old entry at the first-occurrence normalization
of `(p[perm[0]],...,p[perm[4]])`. Maps must also transport each input and output
alphabet, then reorder the full domain. [rays.py](../src/hmec/rays.py) implements
these transformations. No sign reversal is allowed.

## Facet graph reuse

All 73,668 previous facets and 51,973 of the 52,881 additions have
all-ray bases. The 6,676 shared instances come from 1,071 orbits. In
908 mixed bases, 208 ordinary graphs fill 1,398 slots. Each adds rank;
absence of a match is not a non-extremality proof. All 126,549 outside
witnesses reference rays.

The [reuse check](../scripts/check_v04_reuse.py) computes an integer
nullspace basis for each mixed certificate's ray rows. It checks every
catalogued ray in all 120 label frames. Each tight image annihilates this
nullspace, hence is already in the span. The number of ray rows in each
basis is therefore maximal **for this ray catalogue**. The
[receipt](../audit/V04_CROSSCHECK.json) records the exact arithmetic bounds.

| Family | Linked saturated slots | All saturated slots | All 50 from rays |
| --- | ---: | ---: | ---: |
| Single-Q | 35,100 | 35,100 | 702 |
| 32 | 1,150 | 1,150 | 23 |
| 221 | 2,481,950 | 2,481,950 | 49,639 |
| 1112 | 3,384,873 | 3,385,400 | 67,203 |
| Others | 422,979 | 423,850 | 8,074 |
| Total | 6,326,052 | 6,327,450 | 125,641 |

The [v2 rank format](data-format.md#graphs-and-ranks) stores signed integer
indices directly in every family. A nonnegative index addresses the shared
instance table, not a bare orbit. Its permutation and scale matter.
`show --certificates` materializes the ray graph by default, retains the
original `witness_id` on substitutions and computes the resulting model's
own `id`. Join with the expanded rank certificate by
`g.get("witness_id", g["id"])`. Unmatched witnesses stay unchanged.
Use `show --original-graphs` for the stored topologies of this release. The previous
`--prefer-rays` option remains an alias.

## Why the proof works

For a nonzero vector `v` the explicit graph proves membership. If `v=x+y`
in the cone, each globally valid HMEI vanishing at `v` must vanish at both
`x` and `y`, by nonnegativity. The verifier checks the maps on their full
products and checks all fifty exact dot products. After deleting the first
nonzero coordinate of `v`, the 50-by-50 integer minor is nonzero modulo
1,000,003, so the rational and real rank is at least 50. The common nonzero
null vector bounds it above by 50. Thus the common kernel is exactly the
line spanned by `v`. Nonnegative graph coordinates force both summands to
be nonnegative multiples of `v`. This proves extremality in the full cone,
not merely in a tree subcone. Bell-balanced normals alone span at most
41 dimensions; auxiliary globally valid unbalanced inequalities are essential.

## Reproduce

The database alone suffices for `python3 scripts/verify_database.py`.
The importer uses exhaustive edge-crossing tables for small graphs; the
replay uses exact integer variable elimination, rechecks all support images
and substitutions, then uses a separate modular determinant implementation.
The [receipt](../audit/VERIFY_ALL.json) binds input indices and verifier code.
[ray_minors.csv.gz](../audit/ray_minors.csv.gz) contains one headerless
`deleted_column,det_mod_1000003` line per ray in catalogue order.

The [ray import receipt](../audit/RAY_IMPORT.json) describes the historical
preparation of the catalogue on the previous facet snapshot. The
[type1112 migration](../audit/TYPE1112_IMPORT.json) then rebuilt the
instance table and encoded all rank records. Neither `import_rays.py`
nor `integrate_type1112.py` is a replay command. Do not run the historical
importers on the migrated database: the rank tables depend on the exact
ordering of the new instance index. The [v0.3.0 migration](../scripts/integrate_v03.py)
builds a separate delta from a v0.2.0 tree and the two extracted submissions.
It is not needed for verification. See the [import receipt](../audit/V03_IMPORT.json).

The [v0.4.0 importer](../scripts/integrate_v04.py) takes a v0.3.0 tree,
the unpacked December 23 submission and a separate output directory.
The [v0.4.0 receipt](../audit/V04_IMPORT.json) binds source records and
the witness table. Replay needs only the files in this repository.
