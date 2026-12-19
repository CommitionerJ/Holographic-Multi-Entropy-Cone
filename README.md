# Holographic Multi-Entropy Cone Database

**Author and maintainer: Xin-Xiang Ju**

An explicit, certificate-backed database of facet inequalities of the holographic
multi-entropy cone (HMEC). This release concerns **five total boundary labels**,
including the purifier. The first three Bell-balanced families are complete;
two additional collections are included without a completeness claim:

## Class Statistics

Counts are facet **orbits under S5**, not the number of all labeled inequalities.
Each record contains one primitive integer representative. Snapshot: 19 December 2026.

| Class | Facet orbits (source-accepted) | Rank-50 certificates replayed | Historical theorem records not replayed | Complete? |
| --- | ---: | ---: | ---: | --- |
| [702 / Single-Q](data/n=5/single_Q_702) | 702 | 702 | 0 | **Yes**, within this Bell-balanced class |
| [32](data/n=5/type32) | 23 | 23 | 0 | **Yes**, within this Bell-balanced class |
| [221](data/n=5/type221) | 49,639 | 49,639 | 0 | **Yes**, within this Bell-balanced class |
| [1112](data/n=5/type1112) | 4,144 | 3,869 | 275 | **Not established**; growing collection |
| [Others](data/n=5/others) | 6,835 | 6,835 | 0 | **Not established**; growing collection |
| **Total** | **61,343** | **61,068** | **275** | **Not a complete catalogue of all HMEC5 facets** |

All 61,343 records have independently replayed multicontraction validity maps.
The shared graph-realization pool contains 4,328 explicit graphs, with all 220,728
coordinates independently recomputed. No extreme-ray catalogue is included.

**Evidence qualification:** 275 type1112 records were accepted in the source
project using structural theorem proofs, not rank-50 graph certificates.
Their explicit inequalities, independently checked validity maps, available
independent graph witnesses, and historical proof objects are retained. This
export has **not independently replayed those theorem proofs** and does not
count their lower-rank graph bases as facet certificates.
See [Additional Families and Evidence](docs/additional-families.md).

**We prove completeness of the facet classifications in the first three specified
families.** The classification, the construction of the facets, and the proofs of
completeness will be presented in our forthcoming paper. This database makes their
explicit inequalities, graph realizations, and multicontraction certificates
available in a reproducible form. The paper's final title, author list, and
publication identifier will be added when available; none is invented here.

This is **not** a claim to have enumerated every facet of the full HMEC5.
Completeness is relative to the Bell-balanced sign families defined in
[Scope and Completeness](docs/completeness.md). The type221 result uses the
project's accepted computational standard A, not a proof-assistant formalization.
Historical completeness receipts and a fresh per-facet certificate replay are
distinct layers of evidence.

## Contents

- Primitive integer normals and explicit LaTeX expressions, one representative per orbit.
- Exact weighted graphs and their complete 51-coordinate multi-entropy vectors.
- Fifty independent saturated graph witnesses plus a positive-slack graph for
  each portable rank-certified facet; explicit partial bases for the 275 qualified records.
- Terminal-pinned rational weighted multicontraction maps on the full input product space.
- The five type32 and ninety-one type221 coefficient constraints.
- Compact provenance, classification receipts, independent verification tools, and tests.

**There is no extreme-ray catalogue in this release.** A graph used as a facet
witness is not asserted to represent an extreme ray.

## Mathematical Conventions

The labels are `A,B,C,D,E`; `n=5` includes the purifier. All 51 nontrivial unordered
set partitions are retained, in lexicographic restricted-growth-string order.
The graph coordinate is the exact minimum multiway-cut cost. Each crossing edge
is counted once, with no additional replica factor. Normals mean `LHS - RHS >= 0`.

The full space has dimension 51. The ten Bell conditions have rank 10, so the
space of Bell-balanced normals has dimension 41. Facethood is checked using
**rank 50 in the full 51-dimensional space**, not a rank test confined to the
balanced normal space. Region permutations act by `S5`.

The fully resolved multi-entropy is written `S^5`; bipartitions use `S_X` with the
smaller side; higher-order terms use `S^{m}(block:...:block)` with blocks ordered
by size. See [Data Format](docs/data-format.md).

## Browse Locally

From the repository directory, Python 3.11 or later is sufficient to read data:

```bash
python3 scripts/hmec.py list --family type32 --limit 23
python3 scripts/hmec.py list --family type1112 --limit 10
python3 scripts/hmec.py list --family others --limit 10
python3 scripts/hmec.py show 0119aa6f45742cc1a182 --certificates
python3 scripts/hmec.py stats
```

The `show --certificates` output includes the inequality, its contraction map,
rank witness references, and the corresponding explicit graphs. All LaTeX lists
are also directly available in [data/n=5/expressions](data/n=5/expressions).
The five family directories are parallel. Each contains normal, map, graph-reference,
and rank indices plus an English README. Exact graph models are stored once in
the shared pool, not repeated across families.

## Verify

```bash
python3 -m pip install -e '.[verify]'
python3 -m unittest discover -s tests
python3 scripts/verify_database.py
```

The map verifier uses exact Python arithmetic. Graph verification uses NumPy
integer min-sum elimination, with exhaustive reference checks on small graphs.
The batch rank verifier needs a C++17 compiler (`clang++` or `g++`) and uses exact
integer saturation and nonzero modular minors. There is no floating-point rank,
MILP tolerance, or randomized acceptance criterion. See [Verification](docs/verification.md).
Successful replay checks all 61,343 validity maps and 61,068 complete facet
certificates. The 275 historical-theorem records remain explicitly qualified;
a replay PASS must not be described as independent proof of all 61,343 facets.

Fresh results are in [audit](audit). Historical completeness receipts are in
[provenance](provenance); the large original enumeration and nonfacet-proof archives
are deliberately not duplicated in this compact facet release.

## Contact

**Xin-Xiang Ju**  
Email: [juxinxiang21@mails.ucas.ac.cn](mailto:juxinxiang21@mails.ucas.ac.cn)

- Chen-Ning Yang Institute for Advanced Study, Tsinghua University, Beijing, China
- School of Physical Sciences, University of Chinese Academy of Sciences, Beijing, China

These are the public email and affiliations listed in the recent joint paper with
Bartek (Bartlomiej) Czech and collaborators,
[arXiv:2610.27098v2](https://arxiv.org/html/2610.27098v2), cross-checked against
[arXiv:2610.26814v1](https://arxiv.org/html/2610.26814v1).
This source attribution does not designate the other paper authors as database
authors or contacts. See [Contact Provenance](docs/contact.md).

## Citation and Release Status

**When citing or using this database, please consider also citing our previous
paper, Xin-Xiang Ju and Yang Zhao, _The Holographic Multi-Entropy Cone_,
[arXiv:2606.15173](https://arxiv.org/abs/2606.15173), JHEP 09 (2026) 253.**

Use [CITATION.cff](CITATION.cff) for the database author and title, and
[CITATION.bib](CITATION.bib) for BibTeX entries for both the database and the
previous HMEC paper. Once available, please also cite the forthcoming paper
presenting these facet classifications and their completeness proofs.
The previous paper establishes the HMEC framework; it is not cited as if it
already contained the present five-label facet enumeration.

The database, verification code, and documentation are released under the
[MIT License](LICENSE), copyright (c) 2026 Xin-Xiang Ju. The citation request
above is a scholarly request, not an additional license condition.
No archival DOI has been assigned. The license does not apply to externally
linked papers or other third-party material; see [Licensing Scope](LICENSE_STATUS.md).

The mathematical background is
[Ju and Zhao, The holographic multi-entropy cone](https://doi.org/10.1007/JHEP09(2026)253).
The repository organization is inspired by the
[Holographic Entropy Cone database](https://github.com/SergioHC95/Holographic-Entropy-Cone);
HMEC coordinates and q-ary multicontraction maps are different from its ordinary
entropy and binary-cut conventions.
