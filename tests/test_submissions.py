import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from export_submission_example import example
from hmec.core import PARTITIONS, digest, exact_cut
from hmec.rays import APPLY
from hmec.submissions import (Catalogue, check_graph, orbit, parse_bundle,
                              verify_bundle)
from verify_submissions import changed_blobs


class SubmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = example()
        cls.catalogue = Catalogue(ROOT)

    def rejected(self, bundle, message):
        with self.assertRaisesRegex(ValueError, message):
            verify_bundle(bundle, self.catalogue)

    def test_exact_existing_evidence(self):
        r = verify_bundle(self.base, self.catalogue)
        self.assertEqual(r["status"], "PASS")
        self.assertEqual(r["new_facet_orbits"], 0)
        self.assertEqual(r["evidence_updates"], 1)
        self.assertEqual(r["facets"][0]["rational_rank"], 50)
        self.assertFalse(r["completeness_proved"])

    def test_new_orbit_path(self):
        bundle = copy.deepcopy(self.base)
        bundle["facets"][0]["kind"] = "new-facet"
        catalogue = copy.copy(self.catalogue)
        catalogue.normals = {}
        self.assertEqual(verify_bundle(bundle, catalogue)["new_facet_orbits"], 1)

    def test_known_orbit_not_new(self):
        bundle = copy.deepcopy(self.base)
        bundle["facets"][0]["kind"] = "new-facet"
        self.rejected(bundle, "known orbit")

    def test_permuted_duplicate(self):
        normal = self.base["facets"][0]["normal"]
        self.assertTrue(self.catalogue.known(orbit(list(APPLY[37](normal)))))

    def test_missing_domain_point(self):
        bundle = copy.deepcopy(self.base)
        bundle["facets"][0]["validity_map"]["domain"].pop()
        self.rejected(bundle, "domain size")

    def test_bad_terminal_map(self):
        bundle = copy.deepcopy(self.base)
        m = bundle["facets"][0]["validity_map"]["maps"][0]
        m["assignment"][0] = 1 - m["assignment"][0]
        self.rejected(bundle, "terminal pins")

    def test_duplicate_rank_row(self):
        bundle = copy.deepcopy(self.base)
        ids = bundle["facets"][0]["tight_graphs"]
        ids[1] = ids[0]
        self.rejected(bundle, "distinct tight")

    def test_outside_must_be_positive(self):
        bundle = copy.deepcopy(self.base)
        f = bundle["facets"][0]
        f["outside_graph"] = f["tight_graphs"][0]
        self.rejected(bundle, "outside slack")

    def test_false_balance_and_expression(self):
        bundle = copy.deepcopy(self.base)
        bundle["facets"][0]["bell_balanced"] = False
        self.rejected(bundle, "Bell-balance flag")
        bundle = copy.deepcopy(self.base)
        bundle["facets"][0]["latex"] += " + S_A"
        self.rejected(bundle, "LaTeX")

    def test_completeness_not_inferred(self):
        bundle = copy.deepcopy(self.base)
        bundle["completeness_claimed"] = True
        self.rejected(bundle, "separate reviewed proof")

    def test_primitive_integer_not_float_or_bool(self):
        for value in (True, 1.0):
            bundle = copy.deepcopy(self.base)
            bundle["facets"][0]["normal"][0] = value
            self.rejected(bundle, "integer coefficient")

    def test_reject_duplicate_json_keys_and_nonfinite(self):
        for payload in (b'{"x":1,"x":2}', b'{"x":NaN}', b'[]'):
            with self.assertRaises(ValueError):
                parse_bundle(payload)

    def test_rational_graph_exactness(self):
        model = {"bulk_vertices": 1, "edge_weight_denominator": 3,
                 "edges": [[i, 5, 1] for i in range(5)]}
        graph = dict(model, id="G-" + digest(model)[:24], vector_denominator=3,
                     vector_numerators=[exact_cut(model, p) for p in PARTITIONS])
        self.assertEqual(check_graph(graph), graph["vector_numerators"])
        bad = copy.deepcopy(graph)
        bad["vector_numerators"][0] += 1
        with self.assertRaisesRegex(ValueError, "vector mismatch"):
            check_graph(bad)
        bad = copy.deepcopy(graph)
        bad["edges"][0][2] = -1
        with self.assertRaisesRegex(ValueError, "positive edge"):
            check_graph(bad)

    def test_existing_graph_not_copied(self):
        bundle = copy.deepcopy(self.base)
        key = bundle["facets"][0]["tight_graphs"][0]
        bundle["graphs"] = [self.catalogue.graphs[key]]
        self.rejected(bundle, "reuse existing graph")

    def test_new_shared_graph_is_recomputed(self):
        bundle = copy.deepcopy(self.base)
        key = bundle["facets"][0]["tight_graphs"][0]
        catalogue = copy.copy(self.catalogue)
        catalogue.graphs = dict(catalogue.graphs)
        catalogue.checked_graphs = {}
        bundle["graphs"] = [catalogue.graphs.pop(key)]
        self.assertEqual(verify_bundle(bundle, catalogue)["status"], "PASS")
        catalogue.checked_graphs = {}
        bundle["graphs"][0]["vector_numerators"][0] += 1
        with self.assertRaisesRegex(ValueError, "vector mismatch"):
            verify_bundle(bundle, catalogue)


class PullRequestBoundaryTests(unittest.TestCase):
    def test_frozen_evidence_cannot_change(self):
        with patch("verify_submissions.git", return_value=b"M\0data/n=5/facets.json\0"):
            with self.assertRaisesRegex(ValueError, "immutable"):
                changed_blobs("a" * 40, "b" * 40)

    def test_symlink_rejected_before_loading(self):
        with patch("verify_submissions.git", side_effect=[
                b"A\0contributions/example/bundle.json\0", b"120000 blob deadbeef\tfile\0"]):
            with self.assertRaisesRegex(ValueError, "regular file"):
                changed_blobs("a" * 40, "b" * 40)

    def test_accepted_bundle_cannot_be_overwritten(self):
        with patch("verify_submissions.git", side_effect=[
                b"M\0contributions/example/bundle.json\0", b"100644 blob deadbeef\tfile\0"]):
            with self.assertRaisesRegex(ValueError, "append-only"):
                changed_blobs("a" * 40, "b" * 40)

    def test_budget_checked_before_blob_read(self):
        with patch("verify_submissions.git", side_effect=[
                b"A\0contributions/example/bundle.json\0", b"100644 blob deadbeef\tfile\0", b"999999999"]):
            with self.assertRaisesRegex(ValueError, "budget"):
                changed_blobs("a" * 40, "b" * 40)

    def test_no_shell_syntax_in_commit_argument(self):
        with self.assertRaisesRegex(ValueError, "full commit SHA"):
            changed_blobs("HEAD", "b" * 40)


if __name__ == "__main__":
    unittest.main()
