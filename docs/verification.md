# Verification Layers

1. **Representation:** reconstruct partitions; check content hashes, shard
   integrity, IDs, formula equality, coefficient orientation, and counts.
2. **Global validity:** exact rational weighted multicontraction maps, terminal
   pins, coefficient masses, and all full-product pairs. No finite graph sample
   is used as a substitute for global validity.
3. **Graph realization:** recompute every graph's 51 coordinates by integer
   min-sum variable elimination on its edge list. Minimize over all q labels
   when eliminating each internal vertex. Intermediate factors retain the exact
   conditional optimum. A table-size budget produces an error, never a guessed
   value. Exhaustive edge-cost enumeration independently checks small examples.
4. **Facethood:** integer dot products give saturation; a nonzero 50x50 minor
   modulo the prime 1,000,003 gives rank at least 50; the nonzero normal gives
   rank at most 50. A positive-slack graph provides ambient rank 51.
5. **Extremality:** [ray replay](extreme-rays.md) checks all orbit and graph
   bindings, validity maps, exact saturations, 50-row dual minors, and witness
   substitutions. Full replay uses the substituted vectors in the facet checker.
6. **Bounded completeness:** re-enumerate type1112 through eleven RHS terms
   using [the independent procedure](type1112-proof.md). The older full
   single-Q, type32 and type221 campaigns are not rerun.

Run all six layers with `python3 scripts/verify_database.py`. The explicit
`--stage through11` includes all underlying certificate layers and the
ten-term base case. Use `--stage through10` to stop before the extension.
Use `--stage maps`,
`--stage graphs`, `--stage ranks`, or `--stage rays` for separate checks. A stage-specific PASS
must not be advertised as a PASS of all layers. Output includes input hashes,
code hashes, interpreter/compiler details, measured elapsed time, and failures.

The full replay covers 126,549 maps and as many rank-50 certificates.
It checks Bell balance for 126,544 records. For the five flagged records it
checks the precise nonzero Bell responses against their content IDs. The
map and rank requirements are identical for all records.
Current checks bind the 275 archival normals and IDs, recompute all new
minors and positive outside slacks, and verify the entire ray-use histogram.
The full replay also verifies 28,471 extreme-ray orbits. A PASS does not
imply either unrestricted catalogue is complete.

Run `python3 scripts/check_v04_reuse.py` to check that the 908 mixed
bases use the maximum number of independent tight rays available in
this catalogue. The scan uses exactly representable integer slacks
with an absolute-sum bound below 2^53, followed by integer nullspace
tests; no tolerance is used. See [ray reuse](extreme-rays.md#facet-graph-reuse).

Integer costs are bounded before NumPy operations to avoid overflow. Native
saturation uses 128-bit integers and modular products use bounded 64-bit values.
Primal rank checks do not use a numerical tolerance. A zero determinant modulo
the selected prime is a verifier failure requiring investigation, not a proof
that a facet is false. Missing proofs, exceeded budgets, and exceptions are
likewise never converted into mathematical conclusions.

The graph-model facet conclusion uses the standard multicontraction validity
theorem. Its geometric interpretation remains conditional on the specified
graph-geometry correspondence. No claim of formal proof-assistant verification
is made. Unit tests include deliberately invalid maps, graph edge weights, and
dependent rank witnesses.
