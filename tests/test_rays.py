import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hmec.core import PARTITIONS, brute_cut, exact_cut, get_record, iter_records, modular_rank, verify_map
from hmec.rays import (APPLY, canonical, decode_hmei, expand_ray, find_ray,
                       model_kind, resolve_graph, transform_graph)


class RayTests(unittest.TestCase):
    def test_relabeling_direction_and_scale(self):
        g = {"edges": [[i, 5, i + 1] for i in range(5)], "edge_weight_denominator": 1, "bulk_vertices": 1}
        v = [brute_cut(g, p) for p in PARTITIONS]
        key = canonical(v)[0]
        for k in (0, 3, 38, 72, 119):
            permuted = transform_graph(g, k, 3, 2)
            w = [brute_cut(permuted, p) for p in PARTITIONS]
            self.assertEqual(permuted["edge_weight_denominator"], 2)
            self.assertEqual(w, [3 * a for a in APPLY[k](v)])
            self.assertEqual(canonical(w)[0], key)

    def test_zero_and_bad_code(self):
        with self.assertRaises(ValueError):
            canonical([0] * 51)
        for code in (-1, 120, True):
            with self.assertRaises(ValueError):
                decode_hmei(code, [{"normal": [0] * 51}])

    def test_model_uses_bulk_cycles(self):
        graph = {"bulk_vertices": 3, "edges": [[0, 5, 1], [0, 6, 1], [5, 6, 1], [5, 7, 1]]}
        self.assertEqual(model_kind(graph), "non_simple_tree")
        graph["edges"].append([6, 7, 1])
        self.assertEqual(model_kind(graph), "bulk_cycle")

    def test_expanded_graph_and_signed_hmeis(self):
        for key in ("S001", "ER001", "34c040083c03063c74d9"):
            r = expand_ray(ROOT, find_ray(ROOT, key))
            g = r["graph"]
            self.assertEqual([exact_cut(g, p) for p in PARTITIONS],
                             [v*g["edge_weight_denominator"] for v in r["vector"]])
            rows = []
            for s in r["supports"]:
                h = s["normal"]
                verify_map(h, s["certificate"], balanced=False)
                self.assertEqual(sum(a*b for a, b in zip(r["vector"], h)), 0)
                rows.append(h)
            self.assertEqual(len(rows), 50)
            self.assertEqual(modular_rank(rows, 1000033), 50)
            self.assertLess(modular_rank(rows[:-1] + rows[:1]), 50)

    def test_auxiliary_does_not_weaken_facet_check(self):
        seed = next(s for s in iter_records(ROOT, "ray-hmeis") if s["kind"] == "coarsening")
        verify_map(seed["normal"], seed["certificate"], balanced=False)
        with self.assertRaisesRegex(ValueError, "Bell balance"):
            verify_map(seed["normal"], seed["certificate"])
        seed["certificate"]["maps"][0]["assignment"][0] = 999
        with self.assertRaises(ValueError):
            verify_map(seed["normal"], seed["certificate"], balanced=False)

    def test_new_auxiliary_seed(self):
        seeds = list(iter_records(ROOT, "ray-hmeis"))
        self.assertEqual(sum(s["kind"] == "HMEC5" for s in seeds), 325)
        ray = next(r for r in iter_records(ROOT, "rays") if any(
            seeds[t//120]["kind"] == "HMEC5" for t in r["hmeis"]))
        self.assertGreaterEqual(ray["graph_record"], 13709)
        expanded = expand_ray(ROOT, ray)
        for s in expanded["supports"]:
            verify_map(s["normal"], s["certificate"], balanced=False)
        self.assertEqual(modular_rank([s["normal"] for s in expanded["supports"]], 1000033), 50)

    def test_graph_reference(self):
        link = next(l for l in iter_records(ROOT, "graph-ray-links") if l["permutation"] != 0)
        g = next(g for g in iter_records(ROOT, "graphs") if g["id"] == link["id"])
        resolved = resolve_graph(ROOT, g, link)
        self.assertEqual(resolved["witness_id"], g["id"])
        self.assertEqual([exact_cut(resolved, p) for p in PARTITIONS],
                         [v*resolved["edge_weight_denominator"] for v in g["vector_numerators"]])
        for invalid in ({"scale": 0}, {"scale": 2*link["scale"]}, {"permutation": -1}, {"ray_id": "wrong"}):
            with self.assertRaises(ValueError):
                resolve_graph(ROOT, g, {**link, **invalid})

    def test_cli_resolves_all_witnesses(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/hmec.py"),
                                 "show", "999b0386b8bc03d59dea", "--prefer-rays"],
                                check=True, capture_output=True, text=True)
        f = json.loads(result.stdout)
        by_id = {g["witness_id"]: g for g in f["graphs"]}
        self.assertEqual(len(by_id), 51)
        rows = [by_id[k]["vector_numerators"] for k in f["rank_certificate"]["saturated_graph_ids"]]
        self.assertEqual(modular_rank(rows), 50)
        self.assertTrue(all(sum(x*y for x, y in zip(f["normal"], row)) == 0 for row in rows))

    def test_default_and_original_graph_modes(self):
        key = get_record(ROOT, "facets", 61343)["id"]
        def show(option):
            run = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/hmec.py"),
                                  "show", key, option], check=True, capture_output=True, text=True)
            return json.loads(run.stdout)
        linked = show("--certificates")
        original = show("--original-graphs")
        self.assertEqual(linked["rank_certificate"], original["rank_certificate"])
        self.assertTrue(linked["graph_ray_links"])
        self.assertEqual(len(linked["graphs"]), 51)
        for a, b in zip(linked["graphs"], original["graphs"], strict=True):
            self.assertEqual(a.get("witness_id", a["id"]), b["id"])
            self.assertEqual(a["vector_numerators"], b["vector_numerators"])
            self.assertEqual("ray_ref" in a, b["id"] in linked["graph_ray_links"])
            self.assertNotIn("ray_ref", b)

    def test_dual_native_negative_controls(self):
        exe = ROOT / "audit/native_rank"
        if not exe.exists():
            self.skipTest("run the replay to build the checker")
        r = get_record(ROOT, "rays", 0)
        seeds = list(iter_records(ROOT, "ray-hmeis"))
        table = [" ".join(map(str, decode_hmei(t, seeds))) for t in r["hmeis"]]
        for ids, target, message in [(list(range(49))+[0], r["vector"], "minor zero"),
                                     (list(range(50)), [1]*51, "saturation failure")]:
            payload = "\n".join(["50 1", *table, "test " + " ".join(map(str, target + ids))]) + "\n"
            run = subprocess.run([str(exe), "--rays"], input=payload, text=True, capture_output=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(message, run.stderr)


if __name__ == "__main__":
    unittest.main()
