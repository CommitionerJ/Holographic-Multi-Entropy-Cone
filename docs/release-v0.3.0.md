# v0.3.0: 14,183 new extreme rays and 382 new type1112 facets

**Contributors: Xin-Xiang Ju and Eli Root**

## Catalogue changes

| Certified S5 orbits | v0.2.0 | Added | v0.3.0 |
| --- | ---: | ---: | ---: |
| Extreme rays | 13,709 | 14,183 | **27,892** |
| All facets | 73,286 | 382 | **73,668** |
| Type1112 facets (included above) | 16,087 | 382 | **16,469** |

The catalogue now represents **3,215,223 labeled rays** and **8,615,219
labeled facets**. Each ray includes an exact graph and 50 independent
tight HMEIs with validity maps. The 325 new auxiliary HMEIs needed for
1,257 ray proofs are not counted as new facets.

## Type1112 completeness

There are exactly **1,922 Bell-balanced type1112 facet orbits with at most
eleven distinct RHS terms**. The previous 371 through ten terms and the
1,551 at exactly eleven terms are disjoint. Of the latter, 1,169 were
already present and 382 are new. Count negative coordinates after combining
identical terms and canceling, not coefficient multiplicities.

The [computer-assisted proof](../data/n=5/type1112/through-11/PROOF.md)
uses Eli Root's support reduction and an independent reconstruction.
It enumerates 201,024 sections. At exactly eleven terms, 506,911 distinct
strict coefficient directions split into 1,551 facets and 505,360 proven
nonfacets, with none unresolved. The exclusions comprise 502,234 direct
decompositions, 3,052 three-input decompositions and 74 two-sided rotations.
This does not classify longer type1112 inequalities, all HMEC5 facets or
all extreme rays.

## Ray-first graph certificates

All 73,668 facet bases were rebuilt. **72,521** now use only certified rays
for their 50 tight witnesses: 72,148 previous facets and 373 additions.
Another 1,090 use 49 rays, 50 use 48 rays and seven use 47 rays. The
remaining 1,211 slots reuse 226 ordinary graphs. All outside witnesses
are rays. Every facet has rank 50 and a positive-slack graph in dimension 51.

- **3,682,189 of 3,683,400** tight slots (99.9671%) are ray references.
- Compressed rank shards shrink from 6,099,195 to **2,844,528 bytes**.
- The four [ray collections](extreme-rays.md) and their indices occupy
  **2,988,142 bytes**. The new compressed proof inputs occupy **13,921,536
  bytes**. Full enumeration outputs are regenerated, not stored.

## Reader compatibility

Existing facet and ray IDs and global row numbers remain unchanged. New
facet rows are 73,286 through 73,667 and new ray rows 13,709 through 27,891
(zero-based). The [signed v2 references](data-format.md#graphs-and-ranks)
are unchanged in format, but **graph, link and rank tables must come from
the same release**. Use the current minor receipts, not previous basis
metadata. The v0.2.0 tag preserves the old bases.

```bash
python3 scripts/hmec.py list --family type1112 --rhs-max 11 --limit 1922
python3 scripts/hmec.py list --family type1112 --rhs-exact 11 --limit 1551
python3 scripts/hmec.py show HMEC5-type1112-a775363471f95a63d50ea786 --certificates
python3 scripts/hmec.py ray b72e891dff35c366373c --certificates
```

## Reproduce

Use Python 3.11+, NumPy and a C++17 compiler with 128-bit integers.

```bash
python3 -m pip install -e '.[verify]'
python3 scripts/verify_database.py
python3 -m unittest discover -s tests
```

The [full receipt](../audit/VERIFY_ALL.json) covers maps, exact graph
cuts, tightness, modular rank proofs, ray references and both bounded
type1112 sweeps. Earlier single-Q, type32 and type221 enumeration campaigns
are not rerun. See [verification scope](verification.md) and
[contribution terms](../LICENSE_STATUS.md).
