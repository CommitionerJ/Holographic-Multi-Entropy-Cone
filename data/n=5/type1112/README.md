# Bell-balanced type1112

**Contributors: Xin-Xiang Ju and Eli Root**

**67,708 facet orbits**, each with a validity map, 50 independent saturated
witnesses and a strictly positive outside witness. The 51,239 additions
in v0.4.0 include 3,133 with exactly twelve distinct RHS terms.

**Complete through eleven distinct RHS terms**: 1,922 orbits (1, 8, 52, 310,
1,551 for 7 through 11 terms). No claim of completeness above eleven terms.

- [Eleven-term theorem and compressed evidence format](through-11/PROOF.md).
  List all 1,922 from the repository root with
  `python3 scripts/hmec.py list --family type1112 --rhs-max 11 --limit 1922`.
- [List of 371](through-10/list-371.csv), [ten-term proof](through-10/PROOF.md),
  [evidence](through-10/evidence/README.md), [independent replay](../../../docs/type1112-proof.md).
- [Expressions](expressions.tex), [facets](facets.json), [maps](maps.json),
  [rank certificates](rank-certificates.json), [ray-first graph index](graph-realizations.json).
- Global indices 50,364 to 54,507 and 61,343 to 73,667 are unchanged.
  The new records occupy 73,668 to 124,906, inclusive. Use the per-shard offsets.

Historical theorem objects remain available for provenance. The current
[graph certificates](../../../docs/additional-families.md) supersede reliance on them.
