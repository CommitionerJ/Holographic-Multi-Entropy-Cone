import copy
import itertools
import gzip
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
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
        cls.historical = next(f for f in iter_records(ROOT, 'facets')
                              if f['evidence_status'] == 'SOURCE_ACCEPTED_THEOREM_NOT_REPLAYED')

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

    def test_historical_claim_is_not_rank50(self):
        f = self.historical
        c = get_record(ROOT, 'rank-certificates', f['rank_record'])
        self.assertLess(c['rank_lower_bound'], 50)
        self.assertIsNone(c['outside_graph_id'])
        base = ROOT / 'data/n=5/type1112'
        index = json.loads((base / 'historical-certificates.json').read_text())
        records = [json.loads(line) for s in index['shards'] for line in gzip.open(base / s['path'], 'rt')]
        record = records[c['historical_certificate_record']]
        self.assertEqual(record['id'], f['id'])
        self.assertFalse(record['theorem_replayed_in_export'])
        verify_map(f['normal'], get_record(ROOT, 'maps', f['map_record']))

    def test_shared_graph_references_resolve(self):
        graphs = {g['id'] for g in iter_records(ROOT, 'graphs')}
        for f in self.samples:
            links = json.loads((ROOT / 'data/n=5' / f['family'] / 'graph-realizations.json').read_text())
            self.assertTrue(set(links['graph_ids']) <= graphs)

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
        graphs = {g["id"]: g for g in iter_records(ROOT, "graphs")}
        for f in self.samples:
            c = get_record(ROOT, "rank-certificates", f["rank_record"])
            rows = [graphs[g]["vector_numerators"] for g in c["saturated_graph_ids"]]
            self.assertEqual(modular_rank(rows), 50)
            self.assertEqual(modular_rank(rows[:-1] + [rows[0]]), 49)
            self.assertEqual(modular_rank(rows + [graphs[c["outside_graph_id"]]["vector_numerators"]]), 51)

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
