# Eight new HMEC5 facet orbits

`bundle.json` certifies eight facet orbits of the five-label holographic multi-entropy cone (purifier included) that are not in v0.4.0. All eight are Bell balanced. It claims nothing about completeness.

| Facet | Family | Left-hand terms | Right-hand terms | Domain points | Scalar maps | Included graphs | Found by |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `HMEC5-type1112-b3b858ff892104c93b426b44` | type1112 | 2 | 13 | 20 | 27 | 1 | facet test |
| `HMEC5-type1112-9c7ea86dea331d2fc7e3b7e1` | type1112 | 2 | 13 | 20 | 29 | 1 | facet test |
| `HMEC5-type1112-201793969a5e2fe9be077cd4` | type1112 | 2 | 13 | 20 | 29 | 1 | facet test |
| `HMEC5-others-1f8075afcf38f5519e73ac43` | others | 3 | 10 | 40 | 18 | 1 | facet test |
| `HMEC5-others-ab10cc640003e1178aebfa79` | others | 3 | 10 | 45 | 17 | 1 | rotation |
| `HMEC5-others-fab2adbcad2cd4e7921caf2f` | others | 3 | 11 | 40 | 16 | 1 | facet test |
| `HMEC5-others-f47c05cf91741a1edc0bdc99` | others | 4 | 7 | 60 | 17 | 3 | facet test |
| `HMEC5-others-923482ddd947d2c836d4e2d7` | others | 4 | 12 | 60 | 19 | 3 | facet test |

Each facet comes with

- **a proof that it is valid:** weighted rational multicontraction maps on the full product domain;
- **a proof that it is a facet:** 50 graphs that saturate it, with linearly independent vectors, and one graph with positive slack.

The certificates cite 226 graphs. 214 of them are in the released pool and are cited by ID. The other 12 are included. Nine of these 12 are relabelled copies, up to scale, of released graphs or rays (compared by cut vector), and three are new up to relabelling. The copies are included because the released pool has no ID for those labellings. No other bundle is needed.

To check it from the root of the repository:

```bash
python -B scripts/verify_submissions.py --bundle contributions/eli-root-2026-12-25-pr01-b01/bundle.json
```

"Facet test" means that earlier searches by the same contributor had proved the inequality valid, and an exact rank test then showed that it is a facet. "Rotation" means that the facet was reached from an already known one across a common ridge. Which one was not recorded.

AI systems found these facets, made the certificates and ran the checks, under the direction of Eli Root. No human expert has reviewed the certificates.
