# Holographic Multi-Entropy Cone Database

**Contributors: Xin-Xiang Ju and Eli Root**

Maintainer: Xin-Xiang Ju

## Original 702-Facet Contribution and Public Record

**Xin-Xiang Ju is credited with the discovery, multicontraction validity
proofs, exact graph-based facet certification, and completeness proof of the
702 single-Q Bell-balanced HMEC5 facet orbits.** Their derivation and the
class-completeness argument will be presented in the forthcoming paper.
This attribution is distinct from credit for later collaborators' contributions.
It does not assert completeness of all HMEC5 facets.

The earliest public repository event verified here is **19 December 2026,
09:29:57 UTC (17:29:57 China Standard Time)**. GitHub's public event feed
also explicitly records the original baseline commit as public at
09:36:17 UTC that day. See [attribution, timestamp evidence, and limitations](docs/702-attribution-and-public-record.md).
Git author dates and local research dates are not treated as publication dates.
The finite certificates for all 702 facets are replayable; the compact archive
does not independently rerun the original full completeness enumeration.

## Overview

Five boundary labels including the purifier. **73,286 certified facet orbits**
and **13,709 certified extreme-ray orbits**, with exact graph and
multicontraction certificates. See the [v0.2.0 changes](docs/release-v0.2.0.md)
and [rank format migration](docs/data-format.md#graphs-and-ranks).

## Extreme Rays

The [ray catalogue](data/n=5/rays.json) contains **13,709 certified orbits**
(1,568,473 labeled rays). Each has one [graph](data/n=5/ray-graphs.json) and
50 linearly independent, globally valid HMEIs that vanish on the ray.
The graph and dual proofs are checked in all 51 coordinates. This is a lower
bound, **not** an enumeration of all extreme rays.

The [graph-to-ray index](data/n=5/graph-ray-links.json) resolves 1,902 shared
facet witnesses to ray representatives with a permutation and positive scale.
See [Extreme Rays](docs/extreme-rays.md) for provenance, graph types, compressed
proofs, and the precise scope of this reuse.

## Facet Statistics

Counts refer to primitive representatives modulo positive scale and S5.
All 73,286 records have a verified validity map, 50 independent tight graphs
and an outside graph. There are 8,570,999 labeled facets in the catalogue.

| Class | Facet orbits | Scope of completeness |
| --- | ---: | --- |
| [702 / Single-Q](data/n=5/single_Q_702) | 702 | Complete within this Bell-balanced class |
| [32](data/n=5/type32) | 23 | Complete within this Bell-balanced class |
| [221](data/n=5/type221) | 49,639 | Complete within this Bell-balanced class |
| [1112](data/n=5/type1112) | 16,087 | Complete only through ten distinct RHS terms |
| [Others](data/n=5/others) | 6,835 | Not established |
| **Total** | **73,286** | **Not a complete enumeration of HMEC5** |

The [type1112 update](docs/type1112-proof.md) adds 11,943 orbits and completes
the 275 previously partial graph bases without counting them twice. Its
[computer-assisted proof](data/n=5/type1112/through-10/PROOF.md) finds exactly
**371 orbits** with at most ten distinct RHS terms: 159 original and 212 new.
The shared graph pool has 4,866 exact models. Ray references cover 85.18% of
all tight witness slots, with explicit graph fallbacks for the rest.

**We prove completeness of the facet classifications in the first three specified
families.** The classification, the construction of the facets, and the proofs of
completeness will be presented in our forthcoming paper. This database makes their
explicit inequalities, graph realizations, and multicontraction certificates
available in a reproducible form. The paper's final title, author list, and
publication identifier will be added when available.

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
  every facet in all five families.
- Terminal-pinned rational weighted multicontraction maps on the full input product space.
- The five type32 and ninety-one type221 coefficient constraints.
- Compact provenance, classification receipts, independent verification tools, and tests.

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
python3 scripts/hmec.py list --family type1112 --rhs-max 10 --limit 371
python3 scripts/hmec.py list --family others --limit 10
python3 scripts/hmec.py show 0119aa6f45742cc1a182 --certificates
python3 scripts/hmec.py rays --model non_simple_tree --limit 5
python3 scripts/hmec.py ray ER001 --certificates
python3 scripts/hmec.py show 999b0386b8bc03d59dea --original-graphs
python3 scripts/hmec.py stats
```

The `show --certificates` output includes the inequality, its contraction map,
rank witness references, and explicit graphs, preferring certified ray models.
Use `--original-graphs` to request the exact original topologies. All LaTeX lists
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
Full replay checks 73,286 facet certificates, 13,709 extreme-ray certificates
and regenerates the bounded type1112 classification. It does not re-enumerate
the three older complete families.

Fresh results are in [audit](audit). Historical completeness receipts are in
[provenance](provenance); the large original enumeration and nonfacet-proof archives
are deliberately not duplicated in this compact facet release.

## Contact

**Xin-Xiang Ju**  
Email: [juxinxiang21@mails.ucas.ac.cn](mailto:juxinxiang21@mails.ucas.ac.cn)

- Chen-Ning Yang Institute for Advanced Study, Tsinghua University, Beijing, China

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

The original database, verification code, and documentation use the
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
