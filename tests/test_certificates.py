import copy
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hmec.witnesses import ENCODING, WitnessIndex
from hmec.core import (PARTITIONS, brute_cut, exact_cut, expression, get_record,
                       iter_records, modular_rank, verify_map)


class ExactCoreTests(unittest.TestCase):
    def test_partition_counts(self):
        self.assertEqual(len(set(PARTITIONS)), 51)
        self.assertEqual([sum(max(p) + 1 == q for p in PARTITIONS) for q in range(2, 6)], [15, 25, 10, 1])

    def test_bell_rank(self):
        bell = [[int(p[a] != p[b]) for p in PARTITIONS] for a, b in itertools.combinations(range(5), 2)]
        self.assertEqual(modular_rank(bell), 10)

    def test_dependent_rows(self):
        self.assertEqual(modular_rank([[1, 2], [2, 4]]), 1)
        self.assertEqual(modular_rank([[1, 2], [0, 1]]), 2)

    def test_star_all_coordinates(self):
        graph = {"bulk_vertices": 1, "edges": [[i, 5, 1] for i in range(5)]}
        for p in PARTITIONS:
            expected = 5 - max(p.count(b) for b in set(p))
            self.assertEqual(exact_cut(graph, p), expected)
            self.assertEqual(brute_cut(graph, p), expected)

    def test_general_graph_elimination(self):
        rng = random.Random(20261219)
        for bulk in (0, 1, 2, 3):
            graph = {"bulk_vertices": bulk, "edges": [[u, v, rng.randrange(5)]
                     for u, v in itertools.combinations(range(5 + bulk), 2)]}
            for p in PARTITIONS:
                self.assertEqual(exact_cut(graph, p), brute_cut(graph, p))

    def test_isolated_bulk_vertex(self):
        graph = {"bulk_vertices": 3, "edges": [[0, 5, 2], [1, 5, 3], [2, 3, 1]]}
        for p in PARTITIONS:
            self.assertEqual(exact_cut(graph, p), brute_cut(graph, p))

    def test_negative_weight_rejected(self):
        with self.assertRaises(ValueError):
            exact_cut({"bulk_vertices": 0, "edges": [[0, 1, -1]]}, PARTITIONS[0])

    def test_budget_is_not_a_value(self):
        graph = {"bulk_vertices": 1, "edges": [[0, 5, 1]]}
        with self.assertRaises(ValueError):
            exact_cut(graph, PARTITIONS[-1], max_entries=1)


class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = []
        families = set()
        for f in iter_records(ROOT, "facets"):
            if f['family'] not in families and f['evidence_status'] == 'PORTABLE_RANK50_CERTIFICATE':
                cls.samples.append(f)
                families.add(f['family'])
        cls.index = WitnessIndex(ROOT)

    def test_five_parallel_families(self):
        self.assertEqual({f['family'] for f in self.samples}, {'single_Q_702', 'type32', 'type221', 'type1112', 'others'})
        base = ROOT / 'data/n=5'
        catalogue = json.loads((base / 'catalogue.json').read_text())
        for family, count in catalogue['family_counts'].items():
            folder = base / family
            for name in ('facets', 'maps', 'rank-certificates'):
                index = json.loads((folder / (name + '.json')).read_text())
                self.assertEqual(index['records'], count)
                self.assertEqual(sum(s['records'] for s in index['shards']), count)
            summary = json.loads((folder / 'summary.json').read_text())
            self.assertEqual(summary['source_accepted_orbits'], count)
            self.assertEqual(summary['completeness_claimed'], family in ('single_Q_702', 'type32', 'type221'))

    def test_repaired_certificate(self):
        f = get_record(ROOT, "facets", 50367)
        r = get_record(ROOT, "rank-certificates", 50367)
        self.assertEqual(f["id"], "HMEC5-type1112-001f9d9b367af626cf4fb5bd")
        self.assertEqual(r["id"], f["id"])
        self.assertIn(f["id"], json.loads((ROOT / "audit/TYPE1112_IMPORT.json").read_text())["repairs"])
        self.assertEqual(len(r["saturated_refs"]), 50)
        self.assertNotIn("rank_lower_bound", r)
        self.assertEqual(get_record(ROOT, "type1112/historical-certificates", 0)["id"], f["id"])

    def test_old_offsets_and_new_shards(self):
        for i, family in [(50364, "type1112"), (54507, "type1112"), (54508, "others"),
                          (61342, "others"), (61343, "type1112"), (73285, "type1112"),
                          (73286, "type1112"), (73667, "type1112"), (73668, "type1112"),
                          (124906, "type1112"), (124907, "others"), (126548, "others")]:
            f = get_record(ROOT, "facets", i)
            self.assertEqual(f["number"], i)
            self.assertEqual(f["family"], family)
            for collection in ("facets", "maps", "rank-certificates"):
                self.assertEqual(get_record(ROOT, family+"/"+collection, i)["id"], f["id"])
        with self.assertRaises(KeyError):
            get_record(ROOT, "type1112/facets", 54508)

    def test_shared_graph_references_resolve(self):
        for f in self.samples:
            links = json.loads((ROOT / 'data/n=5' / f['family'] / 'graph-realizations.json').read_text())
            self.assertEqual(links["reference_encoding"], ENCODING)
            self.assertTrue(links["ray_instances"])
            for i in links["ray_instances"]:
                self.assertEqual(self.index.graph(i)["id"], self.index.links[i]["id"])
            for j in links["fallback_graphs"]:
                self.assertEqual(self.index.graph(-1-j), self.index.graphs[j])

    def test_invalid_or_bypassed_ray_reference(self):
        for ref in (True, 1.0, len(self.index.links), -len(self.index.graphs)-1):
            with self.assertRaises(ValueError):
                self.index.graph(ref)
        for i, g in enumerate(self.index.graphs):
            if self.index.by_id[g["id"]] >= 0:
                with self.assertRaises(ValueError):
                    self.index.graph(-1-i)
                return
        self.fail("no linked graph")

    def test_through_ten_census(self):
        rows = [f for f in iter_records(ROOT,"type1112/facets") if sum(x<0 for x in f["normal"])<=10]
        self.assertEqual([sum(sum(x<0 for x in f["normal"])==i for f in rows) for i in range(7,11)],
                         [1,8,52,310])
        self.assertEqual(len(rows),371)
        self.assertEqual(sum(f["number"]>=61343 for f in rows),212)

    def test_eleven_term_extension(self):
        rows = [f for f in iter_records(ROOT, "type1112/facets") if sum(x<0 for x in f["normal"]) == 11]
        self.assertEqual(len(rows), 1551)
        self.assertEqual(sum(f["S5_orbit_size"] for f in rows), 181050)
        self.assertEqual([f["number"] for f in rows if f["number"] >= 73286], list(range(73286, 73668)))
        for i, expected in [(73286, 50), (73377, 50)]:
            f = get_record(ROOT, "facets", i)
            r = get_record(ROOT, "rank-certificates", i)
            self.assertEqual(sum(t >= 0 for t in r["saturated_refs"]), expected)
            self.assertGreaterEqual(r["outside_ref"], 0)
            verify_map(f["normal"], get_record(ROOT, "maps", i))
            v = [self.index.graph(t)["vector_numerators"] for t in r["saturated_refs"]]
            self.assertEqual(modular_rank(v, 1000033), 50)
            self.assertTrue(all(sum(a*b for a,b in zip(f["normal"], x)) == 0 for x in v))

    def test_cli_eleven(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/hmec.py"), "list",
                                 "--family", "type1112", "--rhs-exact", "11", "--limit", "2000"],
                                check=True, capture_output=True, text=True)
        ids = [line.split()[0] for line in result.stdout.splitlines()]
        self.assertEqual(ids, [f["id"] for f in iter_records(ROOT, "type1112/facets")
                               if sum(x<0 for x in f["normal"]) == 11])

    def test_ray_use_per_facet(self):
        # Independent saturation-span scan, in original and appended facet order.
        reference = json.loads((ROOT / "audit/V04_CROSSCHECK.json").read_text())
        counts = [sum(t >= 0 for t in r["saturated_refs"]) for r in iter_records(ROOT, "rank-certificates")]
        self.assertEqual(counts[:73668], [50]*73668)
        self.assertEqual(counts.count(50), 125641)
        self.assertEqual(sum(counts), 6326052)
        for part, filename in [(counts[:73668], "baseline"), (counts[73668:], "additions")]:
            payload = "".join(str(n) + "\n" for n in part).encode("ascii")
            self.assertEqual(hashlib.sha256(payload).hexdigest(), reference["ray_rank_sha256"][filename])

    def test_bell_exceptions_require_exact_response_and_map(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        from verify_database import verify_facet_map
        bells = [[int(p[i]!=p[j]) for p in PARTITIONS] for i,j in itertools.combinations(range(5),2)]
        rows = [f for f in iter_records(ROOT, "others/facets") if not f.get("bell_balanced", True)]
        self.assertEqual(len(rows), 5)
        for f in rows:
            cert = get_record(ROOT, "maps", f["number"])
            with self.assertRaisesRegex(ValueError, "Bell balance"):
                verify_map(f["normal"], cert)
            verify_facet_map(f, cert, bells)
            with self.assertRaisesRegex(ValueError, "Bell flag"):
                verify_facet_map(dict(f, id="not-registered"), cert, bells)
            with self.assertRaisesRegex(ValueError, "Bell response"):
                verify_facet_map(dict(f, normal=[0]*51), cert, bells)
            cert["domain"].pop()
            with self.assertRaisesRegex(ValueError, "full product"):
                verify_facet_map(f, cert, bells)

    def test_twelve_term_catalogue(self):
        rows = [f for f in iter_records(ROOT,"type1112/facets") if sum(x<0 for x in f["normal"])==12]
        self.assertEqual(len(rows), 5511)
        self.assertEqual(sum(f["number"] >= 73668 for f in rows), 3133)
        self.assertEqual(sum(f["S5_orbit_size"] for f in rows), 650910)
        cat = json.loads((ROOT / "data/n=5/catalogue.json").read_text())
        self.assertEqual(cat["type1112_complete_subclass"]["max_distinct_rhs_terms"], 11)

    def test_cli_bell_filter(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "scripts/hmec.py"), "list",
                                 "--bell-balance", "unbalanced"], check=True, capture_output=True, text=True)
        ids = [line.split()[0] for line in result.stdout.splitlines()]
        self.assertEqual(ids, json.loads((ROOT / "audit/V04_IMPORT.json").read_text())["non_bell_balanced"])

    def test_mixed_graph_expansion(self):
        f = get_record(ROOT, "facets", 126484)
        rank = get_record(ROOT, "rank-certificates", f["rank_record"])
        expanded = self.index.expand(rank)
        self.assertEqual(len(expanded["graphs"]), 51)
        self.assertEqual(len(expanded["graph_ray_links"]), 42)  # 41 tight plus one outside
        rows = []
        for g in expanded["graphs"]:
            v = [exact_cut(g, p) for p in PARTITIONS]
            self.assertEqual(v, [x*g["edge_weight_denominator"] for x in g["vector_numerators"]])
            rows.append(v)
        slacks = [sum(a*b for a,b in zip(f["normal"], v)) for v in rows]
        self.assertEqual(slacks[:50], [0]*50)
        self.assertGreater(slacks[50], 0)
        self.assertEqual(modular_rank(rows, 1000033), 51)

    def test_rotation_rejects_bad_side(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import verify_through11 as proof
        i, direction, minus, plus = proof.read("rotations")[0]
        self.assertEqual(i, 1360)
        # Primitive target from row 1360 of the independently sorted sweep.
        h = [-60, 0, -39, 0, 0, -29, 0, -9, 0, 0, -70, 0, -50, 148, 0, 0, -10,
             0, 0, 0, 0, 0, 0, 0, 0, -10, 0, 0, 0, 0, 0, 0, 0, 0,
             0, 0, 0, 0, 0, -20, 0, 0, -30, 0, 0, 0, 0, 0, -70, 0, 140]
        proof.rotation(h, direction, minus, plus)
        bad = copy.deepcopy(plus)
        bad[3][0] += 1
        with self.assertRaises(ValueError):
            proof.rotation(h, direction, minus, bad)

    def test_all_families_maps(self):
        for f in self.samples:
            verify_map(f["normal"], get_record(ROOT, "maps", f["map_record"]))
            self.assertEqual(f["latex"], expression(f["normal"]))

    def test_missing_domain_point_rejected(self):
        for f in self.samples:
            c = get_record(ROOT, "maps", f["map_record"])
            c["domain"].pop()
            with self.assertRaises(ValueError):
                verify_map(f["normal"], c)

    def test_bad_pin_rejected(self):
        f = self.samples[0]
        c = get_record(ROOT, "maps", f["map_record"])
        c["maps"][0]["assignment"][0] = 999
        with self.assertRaises(ValueError):
            verify_map(f["normal"], c)

    def test_bad_mass_rejected(self):
        f = self.samples[-1]
        c = get_record(ROOT, "maps", f["map_record"])
        c["maps"][0]["weight"][0] += 1
        with self.assertRaises(ValueError):
            verify_map(f["normal"], c)

    def test_changed_normal_rejected(self):
        f = copy.deepcopy(self.samples[0])
        f["normal"][50] += 1
        with self.assertRaises(ValueError):
            verify_map(f["normal"], get_record(ROOT, "maps", f["map_record"]))

    def test_full_rank_reference(self):
        vectors = self.index.vectors()
        for f in self.samples:
            c = get_record(ROOT, "rank-certificates", f["rank_record"])
            rows = [vectors[i] for i in c["saturated_refs"]]
            self.assertEqual(modular_rank(rows), 50)
            self.assertEqual(modular_rank(rows[:-1] + [rows[0]]), 49)
            self.assertEqual(modular_rank(rows + [vectors[c["outside_ref"]]]), 51)

    def test_native_rejects_dependent_witnesses(self):
        exe = ROOT / "audit/native_rank"
        if not exe.exists():
            self.skipTest("run full database verification to build native checker")
        saturated = "0 1 " + " ".join(["0"] * 49)
        normal = "1 " + " ".join(["0"] * 50)
        payload = "2 1\n" + saturated + "\n" + normal + "\nfake " + normal + " " + " ".join(["0"] * 50) + " 1\n"
        run = subprocess.run([str(exe)], input=payload, text=True, capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("minor zero", run.stderr)


if __name__ == "__main__":
    unittest.main()
