# v0.4.0: 52,881 additional facets and 579 new extreme rays

**Contributors: Xin-Xiang Ju and Eli Root**

## Catalogue changes

| Certified S5 orbits | v0.3.0 | Added | v0.4.0 |
| --- | ---: | ---: | ---: |
| Facets | 73,668 | 52,881 | **126,549** |
| Type1112 (included above) | 16,469 | 51,239 | 67,708 |
| Others (included above) | 6,835 | 1,642 | 8,477 |
| Extreme rays | 27,892 | 579 | **28,471** |

The additions comprise **52,874 new facet orbits** and **seven previously
listed orbits** not included in v0.3.0. These counts compare primitive
representatives under all 120 label permutations. The catalogue represents
**14,900,831 labeled facets** and **3,283,623 labeled extreme rays**.

The five-label collection now contains 126,544 Bell-balanced facet orbits
and five with nonzero Bell responses. All five are in `others` and have
the same full-product map and rank-50 certificates as the balanced entries.
Their individual Bell responses are in the [verification receipt](../audit/VERIFY_ALL.json).

## Type1112

The catalogue includes **5,511 certified examples with exactly twelve distinct
RHS terms**: 2,378 from v0.3.0 and 3,133 additions. The remaining 48,106
type1112 additions have 13 to 23 distinct RHS terms. The
[bounded theorem](../data/n=5/type1112/through-11/PROOF.md) covers the
1,922 Bell-balanced type1112 orbits with **at most eleven** such terms.
Count distinct negative coordinates after combining and cancelling terms.

## Graph realizations

All **73,668** earlier facets now have 50 independent tight ray witnesses.
Of these, 72,521 retain their previous bases and 1,147 have been completed.
Among the additions, 51,973 also have full ray bases. In total:

- **125,641** facets use certified rays for every tight witness.
- **908** use 41 to 49 rays and complete their bases with ordinary graphs.
- **6,326,052 of 6,327,450** tight references (99.9779%) point to rays.
  The other 1,398 slots share 208 graph models. All outside witnesses are rays.

The [reuse check](../audit/V04_CROSSCHECK.json) tests every ray orbit and
permutation against all mixed bases. None offers a further rank gain.
Only the 50 independent tight witnesses and one outside witness are
referenced per facet. The [ray collections](extreme-rays.md) and their
indices use 4,036,873 bytes. The compressed rank shards use 4,457,481 bytes.

## Compatibility and verification

Existing facet and ray IDs and global record numbers are unchanged.
New facets occupy rows 73,668 through 126,548, and new rays occupy rows
27,892 through 28,470 (zero-based). Use [signed v2 references](data-format.md#graphs-and-ranks)
with the graph, link and rank indices from the same version. The optional
`bell_balanced` flag defaults to true. The five nonzero responses are
marked explicitly with `false`.

```bash
python3 scripts/hmec.py list --family type1112 --rhs-exact 12 --limit 5511
python3 scripts/hmec.py list --bell-balance unbalanced
python3 scripts/hmec.py show HMEC5-others-0fdf9907fc49dd9318999fb8 --certificates
python3 scripts/hmec.py ray ef6bc30caf2fe50e6318 --certificates
```

For full replay, use Python 3.11+, NumPy and a C++17 compiler with
128-bit integers:

```bash
python3 -m pip install -e '.[verify]'
python3 scripts/verify_database.py
python3 scripts/check_v04_reuse.py
python3 -m unittest discover -s tests
```

The [full replay](verification.md) checks every included facet and extreme ray
and regenerates the bounded type1112 results through eleven terms.
See the [import receipt](../audit/V04_IMPORT.json),
[scope of completeness](completeness.md) and
[contribution terms](../LICENSE_STATUS.md).
