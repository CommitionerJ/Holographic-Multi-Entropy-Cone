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
5. **Completeness:** historical coefficient-model closure, exhaustive enumeration,
   and full classification coverage. These are separate from per-facet replay;
   this script does not rerun the large historical completeness campaign.

Run all layers 1-4 with `python3 scripts/verify_database.py`. Use `--stage maps`,
`--stage graphs`, or `--stage ranks` for separate checks. A stage-specific PASS
must not be advertised as a PASS of all layers. Output includes input hashes,
code hashes, interpreter/compiler details, measured elapsed time, and failures.

The full replay covers 61,343 maps and 61,068 portable rank-50 certificates. For
275 imported type1112 theorem records, it checks only the available independent
saturated graph basis; it does not replay the structural theorem. The report's
`facethood_scope.all_catalogued_facethood_replayed` is therefore false. A PASS
means all declared portable checks succeeded, not that these 275 historical
facet claims have been independently re-established.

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
