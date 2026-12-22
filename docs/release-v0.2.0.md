# v0.2.0: 13,709 extreme-ray orbits and 11,943 new HMEC5 facet orbits

## What's new

**Contributors: Xin-Xiang Ju and Eli Root**

- Browse [13,709 certified extreme-ray orbits](extreme-rays.md), representing
  1,568,473 labeled rays. Each includes a graph and 50 independent tight
  HMEIs with validity certificates. Shared templates encode the 685,450
  support references. The four compressed ray collections, including their
  indices, occupy 1,062,054 bytes.
- Add **11,943** [type1112 facet orbits](../data/n=5/type1112/README.md)
  and finish the 275 partial graph bases from the original list. The 275
  are repairs, not new orbits. The catalogue grows from 61,343 to **73,286**
  facet orbits (8,570,999 labeled facets). Every entry now has a direct
  rank-50 graph certificate in all 51 coordinates.
- Include the [computer-assisted completeness proof](type1112-proof.md)
  for Bell-balanced type1112 with at most ten distinct RHS terms. Exactly
  **371** orbits qualify: 159 old and 212 new. This does not classify longer
  inequalities or enumerate every HMEC5 facet or extreme ray.
- Reuse extreme rays in all five facet families. **3,121,288 of 3,664,300**
  tight slots (85.18%) reference rays; 1,143 bases use them exclusively.
  The compressed rank shards shrink from 8,580,443 to 6,099,195 bytes
  (28.9% smaller) despite the larger catalogue.

## Migrating a reader

Existing facet IDs and zero-based global row numbers stay unchanged. Read
`first_record` per shard: type1112 now occupies two ranges. A flat file
reader **must** support [hmec-ray-first-v2](data-format.md#graphs-and-ranks).
The new `saturated_refs` and `outside_ref` replace repeated graph ID strings.
For a nonnegative reference, look up the ray instance, then the ray orbit,
terminal permutation and positive scale. For a negative reference, use the
original graph row `-1-ref`. The 2,964 unmatched models remain explicit
graphs; no unverified extreme rays have been introduced.

`show --certificates` expands the original ID fields and prefers ray models.
`show --original-graphs` restores the exact original topologies. Equal
vectors need not have identical edges. Join each materialized model using
`graph.get("witness_id", graph["id"])`. [Example decoder](../src/hmec/witnesses.py).

```bash
python3 scripts/hmec.py ray ER001 --certificates
python3 scripts/hmec.py show 999b0386b8bc03d59dea --certificates
python3 scripts/hmec.py show 999b0386b8bc03d59dea --original-graphs
python3 scripts/hmec.py list --family type1112 --rhs-max 10 --limit 371
```

## Verification

Use Python 3.11+, NumPy and a C++17 compiler supporting 128-bit integers.

```bash
python3 -m pip install -e '.[verify]'
python3 -m unittest discover -s tests
python3 scripts/verify_database.py
```

The [full replay](../audit/VERIFY_ALL.json) checks all maps, graph vectors,
ray substitutions and exact rank certificates. It compares all 12,218
submitted minor residues and outside slacks and independently regenerates
the bounded type1112 classification. It does not rerun the historical
single-Q, type32 or type221 enumeration campaigns.
