# Facet Submission Format v1

The file is UTF-8 JSON, at
`contributions/<lowercase-slug>/bundle.json`. All prose must be English. No pickle,
solver binary, Python callback, remote executable, or compressed archive is read
by the intake. Duplicate JSON keys and nonfinite numbers are rejected.

## Bundle Fields

| Field | Meaning |
| --- | --- |
| `schema` | Exactly `hmec-facet-submission-v1` |
| `labels` | Exactly `["A", "B", "C", "D", "E"]`, including the purifier |
| `license` | Exactly `MIT` |
| `title` | Short descriptive English title |
| `provenance` | Discovery, proof, implementation, source, and material AI-assistance history |
| `completeness_claimed` | `false`; completeness has a separate review process |
| `contributors` | Objects with `name`, `github` (without `@`), and `roles` |
| `graphs` | Shared new graph records, omitted from this list when already in the database |
| `facets` | One to 100 facet objects |

Allowed roles are `discovery`, `validity-proof`, `graph-witnesses`,
`independent-verification`, `software`, `curation`, and `documentation`.
Provide only public contact details that the person has agreed to disclose.

## Facet Fields

| Field | Meaning |
| --- | --- |
| `local_id` | Unique within the bundle; letters, digits, `_`, `-` |
| `kind` | `new-facet` or `evidence-update` |
| `existing_facet_id` | Required for an evidence update; identifies the existing orbit |
| `normal` | 51 signed integers, gcd 1, meaning LHS minus RHS |
| `latex` | Exact output of `hmec.core.expression(normal)` |
| `bell_balanced` | Boolean; checked against all ten Bell directions |
| `family` | `single_Q_702`, `type32`, `type221`, `type1112`, or `others` |
| `contributors` | GitHub handles appearing in the bundle's contributor list |
| `validity_map` | Full-product weighted multicontraction certificate, below |
| `tight_graphs` | Exactly 50 distinct graph ID strings |
| `outside_graph` | Graph ID with strictly positive slack |

The canonical partition order is `list(hmec.core.PARTITIONS)`, the 51 nontrivial
five-label restricted-growth strings in lexicographic order. Coefficients are
bounded in absolute value by 10^9 in the standard intake. They are not rounded.
Positive rescalings and all 120 label permutations are identified. A `new-facet`
that matches a released or previously accepted orbit is rejected as a duplicate.
Use `evidence-update` to contribute a smaller or independently produced proof
of an existing orbit, and say what improves on the previous evidence.

The verifier derives the sign family from the normal. For balanced normals,
single-Q means the only positive coordinate is S^5; types 32, 221, and 1112
have positive support S^5 and the corresponding block-size partition. Other
supports, and non-Bell-balanced examples, are assigned to `others`.
These labels alone are not a completeness assertion.

## Map Encoding

```json
{
  "left": [50],
  "domain": [[0], [1], [2], [3], [4]],
  "maps": [
    {"rho": 0, "weight": [1, 1], "assignment": [0, 0, 0, 0, 1]}
  ]
}
```

This is an encoding illustration, **not a complete facet certificate**. `left`
lists each positive coordinate once; its integer coefficient is the input
Hamming weight. `domain` must equal the complete lexicographic Cartesian product
of the block alphabets in that specified order. `rho` is a negative-coordinate
index. Each positive rational `weight = [numerator, denominator]` multiplies a
complete scalar `assignment` on the domain. Its terminal pins must agree with
the RHS partition. Weights at each RHS coordinate must sum exactly to minus
that coefficient. All pairs of input points are checked, not just observed or
boundary points. Fractional and deterministic certificates use the same format.

Standard limits: at most 625 domain points, 1,024 scalar maps, and 10,000,000
pair-map comparisons per facet. A certificate exceeding these bounds needs a
reviewed budget extension or another exact proof format. A rejection by this
certificate class is not proof that the inequality is invalid.

## Shared Graphs

```json
{
  "id": "G-<first 24 hexadecimal characters of model SHA-256>",
  "model_sha256": "<full model SHA-256>",
  "bulk_vertices": 1,
  "edge_weight_denominator": 1,
  "edges": [[0, 5, 1], [1, 5, 1], [2, 5, 1], [3, 5, 1], [4, 5, 1]],
  "vector_denominator": 1,
  "vector_numerators": ["replace with all 51 exact integer coordinates"]
}
```

Terminals are vertices 0 through 4 and bulk vertices start at 5. Every edge
`[u,v,w]` has `u < v` and weight `w / edge_weight_denominator`. Omit zero edges,
combine parallel edges, sort the edge list, and reduce the common denominator.
The model hash is `hmec.core.digest` applied to exactly these three fields:
`bulk_vertices`, `edge_weight_denominator`, `edges`.

All 51 cut coordinates are recomputed by exact integer min-sum elimination.
For a rational vector the verifier checks, coordinate by coordinate,
`raw_cut * vector_denominator == vector_numerator * edge_weight_denominator`.
No planarity or tree-only assumption is made. Graphs can be reused arbitrarily
between facets. Reference existing IDs in the released pool or previously
accepted bundles; do not copy their model into `graphs` again.

The standard graph budget is 64 bulk vertices, 1,024 edges, edge numerators up
to 10^12, denominators up to 10^9, and at most 2,000,000 entries per elimination
table. At most 2,000 new graphs are allowed per bundle. Actual tractability
depends on elimination width, not just the vertex count.

## Acceptance and Receipts

The exact lower bound is rank 50 modulo at least one of 1,000,003, 1,000,033,
or 1,000,037. Exact saturation gives the matching upper bound over Q. The
positive-slack witness supplies the 51st ambient direction. Together with the
global multicontraction proof, this certifies a facet in the stated graph model.
A modular failure is a failure to certify, not a proof of non-facethood.

The JSON receipt records normals' hashes, S5 orbit sizes, map pair counts,
Bell responses, modular ranks, outside slack numerators, and verifier hashes.
`outside_slack_numerator` uses raw integer edge numerators, not a rounded or
denominator-normalized entropy. The receipt does not independently establish a
graph-to-geometry dictionary or a completeness theorem.

## Working Example

Export a real, known facet as an **evidence-update example**:

```bash
python -B scripts/export_submission_example.py --record 0 --output /tmp/hmec-example.json
python -B scripts/verify_submissions.py --bundle /tmp/hmec-example.json
```

The example reuses released graph IDs and is not a claim of new scientific work.
Replace its placeholder contributor/provenance fields and explain an actual
improvement before proposing an evidence update. For a new facet, change `kind`
to `new-facet`, omit `existing_facet_id`, and provide the new normal and proofs.
