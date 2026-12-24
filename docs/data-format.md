# Data Format

All paths below are relative to `data/n=5`. The index files `facets.json`,
`maps.json`, `graphs.json`, and `rank-certificates.json` identify gzip-compressed
JSONL shards. Shards contain at most 1,000 records and are constrained to be
smaller than 16 MiB. Each index includes the compressed SHA-256, byte length,
uncompressed SHA-256, record count, and zero-based first record number.
The five parallel directories are `single_Q_702`, `type32`, `type221`, `type1112`,
and `others`. Their facet/map/rank shards are referenced by the global indices;
family indices retain global offsets. Graph models are shared, with per-family
`graph-realizations.json` links. `catalogue.json` records counts and evidence states.

`coordinates.json` supplies the one shared order of the 51 partitions. A partition
is a restricted-growth string of length five. For example `[0,0,1,1,2]` is
`AB:CD:E`. Block numbers start at zero and are canonicalized by first occurrence.
The all-zero (one-block) partition is omitted. No ordinary-entropy-only projection
or symmetry average is substituted for this full space.

## Facets

Each record includes `id`, `source_id`, `family`, `normal`, `latex`, `number`,
`map_record`, `rank_record`, and `normal_sha256`. Primitive normals have gcd one
and orientation `LHS - RHS >= 0`; signs are never reversed merely to canonicalize.
IDs bind the given terminal frame, and historical IDs remain searchable aliases.
`S5_orbit_size` and `S5_stabilizer_order` describe the full label action.
`fixed_sigma_orbit_size` describes the stabilizer of the selected second LHS
partition (order 12 for type32 and 8 for type221).
The corresponding order for type1112 is 12. `others` has no fixed second partition.
`evidence_status` is `PORTABLE_RANK50_CERTIFICATE` for every current record.
The optional `bell_balanced` flag defaults to true. The five records with
nonzero Bell responses explicitly set it to false. Type1112 spans two global
ranges (50,364-54,507 and 61,343-124,906 inclusive); others spans 54,508-61,342
and 124,907-126,548. All previous records keep their offsets. Read `first_record`
per shard. Family-local file suffixes are not global row numbers.

`map_record` and `rank_record` are zero-based record numbers in the corresponding
collections. The referenced records must have the same facet ID. Shared graph
IDs are hashes of the exact graph model, not of a source filename.

## Maps

`left` lists the positive normal coordinates, and `domain` is their **complete
Cartesian product in that order**. Each scalar map has an RHS coordinate `rho`,
an `assignment` indexed by domain position, and positive rational `weight=[p,q]`.
Several scalar maps can contribute to one RHS coordinate. Their weights sum
exactly to its negative normal coefficient. All terminal pins and every pair of
domain points must satisfy the weighted Hamming contraction condition.

This representation allows fractional multicontraction certificates without
coercing them to an incorrectly assumed single deterministic map.

## Graphs and Ranks

Terminals are vertices `0,...,4` in A,...,E order. Internal vertices start at 5.
`edges` contains undirected triples `[u,v,w]` with `u<v`; the actual edge weight
is `w/edge_weight_denominator`. The original facet graph pool uses denominator 1.
Normalized ray realizations can have a larger denominator.
Zero edges and isolated internal vertices are omitted. No terminal is deleted.
`vector_numerators/vector_denominator` gives all 51 exact cut costs of a facet
witness, with vector denominator 1. See [Extreme Rays](extreme-rays.md) for the
aligned `rays` and `ray-graphs` collections, `ray-hmeis`, and `graph-ray-links`.

The rank indices declare `reference_encoding: hmec-ray-first-v2`. Each rank
row stores **50 signed integers** in `saturated_refs` and one in `outside_ref`.
They are in the **same terminal frame as the facet normal**:

- If `ref >= 0`, read row `ref` of `graph-ray-links`. This is an oriented
  ray instance: use its `ray_record` in both `rays` and `ray-graphs`, verify
  `ray_id`, then apply `permutation` and multiply by the positive `scale`.
  Its `id` is the original graph ID; reading that model is optional for use.
- If `ref < 0`, read row `-1-ref` in `graphs`. This is allowed only for
  witnesses without a certified ray match. Zero is a valid ray index.

Family `graph-realizations.json` files list distinct `ray_instances` and
`fallback_graphs` as **unsigned row numbers** in their respective tables.
In v0.4.0 the shared graph table contains 6,676 linked models followed by
208 fallback models. The signed reference rule above remains unchanged.
Graph and link offsets are local to this release.
Facet and ray record numbers from v0.3.0 remain stable. Do not join rank
rows to a different release's link table or determinant receipts.
Use [WitnessIndex](../src/hmec/witnesses.py) or `show --certificates` for
the expanded v1 ID fields `saturated_graph_ids` and `outside_graph_id`.
Use `show --original-graphs` for the exact models in the current graph
table, or the v0.3.0 tag for the former bases. The older optional fields
describing submitted minors, slacks and basis sources do not apply to the
reselected witnesses; use the current rank receipt instead.

Fresh replay selects a nonzero normal coordinate, deletes that column, computes the
50x50 determinant modulo 1,000,003, checks exact saturation, and checks strictly
positive outside slack. The residues and deleted columns are in
`audit/rank_minors.csv`. One nonzero modular minor is a deterministic certificate.

The separate `type1112/historical-certificates` collection is archival.
All 275 previously partial bases now have fifty rows and an outside witness.
The index of their earlier prefixes is in `audit/TYPE1112_IMPORT.json`.

## Provenance

The importer reads source archives without modification. Source SHA-256 values
are in `audit/IMPORT.json`. Historical receipts with absolute research-workspace
prefixes are sanitized to `$SOURCE_ROOT`; each wrapper retains the original hash
and explicitly identifies the transformation. Their old referenced files are not
implicitly claimed to be present in this compact repository.
