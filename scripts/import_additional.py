#!/usr/bin/env python3
"""Import accepted 1112 and other facets without mutating research projects."""
import argparse
import collections
from fractions import Fraction as F
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hmec.core import (PARTITIONS as P, digest, expression, file_hash, iter_records,
                       read_json, require, verify_map, write_json)
from import_recovery import Shards

FAMILIES = ("single_Q_702", "type32", "type221", "type1112", "others")


def fraction(x):
    return F(*x) if isinstance(x, list) else F(x)


def primitive(vector):
    v = list(map(fraction, vector))
    denominator = math.lcm(*(x.denominator for x in v))
    integers = [int(x * denominator) for x in v]
    common = math.gcd(*integers)
    require(common > 0, "zero normal")
    return [x // common for x in integers], F(denominator, common)


def family(h):
    positive = [j for j, x in enumerate(h) if x > 0]
    if positive == [50]:
        return "single_Q_702"
    if len(positive) == 2 and 50 in positive:
        p = P[next(j for j in positive if j != 50)]
        sizes = sorted(p.count(b) for b in set(p))
        return {(2, 3): "type32", (1, 2, 2): "type221", (1, 1, 1, 2): "type1112"}.get(tuple(sizes), "others")
    return "others"


def permutations():
    result = []
    for perm in itertools.permutations(range(5)):
        cols = []
        for p in P:
            v = [0] * 5
            for i in range(5):
                v[perm[i]] = p[i]
            names = {}
            canonical = tuple(names.setdefault(x, len(names)) for x in v)
            cols.append(P.index(canonical))
        inverse = [cols.index(i) for i in range(51)]
        result.append((perm, cols, inverse))
    return result


PERMS = permutations()


def orbit_key(h):
    fam = family(h)
    target = {"type32": 2, "type221": 9, "type1112": 13}.get(fam)
    sigma = next((j for j, c in enumerate(h) if c > 0 and j != 50), None)
    actions = [inverse for _, cols, inverse in PERMS if target is None or cols[sigma] == target]
    return fam, min(tuple(h[i] for i in inverse) for inverse in actions)


def map_record(raw, default_h=None):
    if "certificate" in raw and "maps" not in raw:
        raw = raw["certificate"]
    normal, scale = primitive(raw.get("h", raw.get("normal", default_h)))
    left = raw.get("left", raw.get("positive_partitions", raw.get("positive_indices")))
    if left is None:
        require(family(normal) == "type1112" and normal[13] > 0, "missing explicit map input order")
        left = [50, 13]
    domain = raw.get("domain", [list(x) for x in itertools.product(*(range(max(P[j]) + 1) for j in left))])
    maps = []
    for m in raw["maps"]:
        rho = m.get("rho", m.get("partition", m.get("rhs_index")))
        weight = fraction(m["weight"]) if "weight" in m else F(m["numerator"], raw["denominator"])
        weight *= scale
        maps.append({"rho": rho, "assignment": m.get("assignment", m.get("image", m.get("values"))),
                     "weight": [weight.numerator, weight.denominator]})
    certificate = {"left": left, "domain": domain, "maps": maps}
    verify_map(normal, certificate)
    return normal, certificate


class Importer:
    def __init__(self, source):
        self.source = source.resolve()
        self.old = self.source / "HMEC5_1112_COMPLETE_ENUM_20261002"
        self.cont = self.source / "HMEC5_1112_CONTINUOUS_20261009"
        self.ridge = self.source / "HMEC5_RIDGE_ROTATION_20261013"
        self.audit = ROOT / "audit/additional_import"
        self.audit.mkdir(parents=True, exist_ok=True)
        self.hashes, self.errors, self.duplicates = {}, [], []
        self.entries, self.seen = {}, {}
        self.graphs = {g["id"]: g for g in iter_records(ROOT, "graphs")}
        self.raw_graphs = {}
        self.current_facets = list(iter_records(ROOT, "facets"))
        for f in self.current_facets:
            self.seen[orbit_key(f["normal"])] = f["id"]
        self.pool_dependencies = set()
        self.want = {}
        self.rank_partial = {}

    def load(self, path, expected=None):
        path = Path(path)
        require(path.exists() and not path.stat().st_flags & 0x40000000, "not locally resident: " + str(path))
        raw = path.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if expected:
            require(sha == expected, "source hash mismatch: " + str(path))
        self.hashes[str(path.relative_to(self.source))] = sha
        return json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)

    def graph(self, model, vector):
        require(len(vector) == 51 and all(type(x) is int for x in vector), "integer vector required")
        denominator = model.get("edge_weight_denominator", 1)
        require(denominator == 1, "noninteger graph needs an explicit adapter")
        key = tuple(tuple(e) for e in model["edges"])
        if key in self.raw_graphs:
            ident = self.raw_graphs[key]
            require(self.graphs[ident]["vector_numerators"] == vector, "conflicting graph vector")
            return ident
        edges = collections.Counter()
        for u, v, w in model["edges"]:
            require(all(type(x) is int for x in (u, v, w)) and u != v and w >= 0 and
                    0 <= u < 5 + model["bulk_vertices"] and 0 <= v < 5 + model["bulk_vertices"], "invalid graph edge")
            if w:
                edges[tuple(sorted((u, v)))] += w
        active = sorted({v for uv in edges for v in uv if v >= 5})
        rename = {v: i + 5 for i, v in enumerate(active)}
        m = {"bulk_vertices": len(active), "edge_weight_denominator": 1,
             "edges": sorted([rename.get(u, u), rename.get(v, v), w] for (u, v), w in edges.items())}
        sha = digest(m)
        ident = "G-" + sha[:24]
        rec = {"id": ident, **m, "model_sha256": sha, "vector_numerators": vector, "vector_denominator": 1}
        require(ident not in self.graphs or self.graphs[ident] == rec, "graph hash/vector collision")
        self.graphs[ident] = rec
        self.raw_graphs[key] = ident
        return ident

    def images(self, model, vector, full=True):
        ids = []
        for perm, cols, inverse in PERMS:
            if not full and cols[13] != 13:
                continue
            edges = [[perm[u] if u < 5 else u, perm[v] if v < 5 else v, w] for u, v, w in model["edges"]]
            ids.append(self.graph(dict(model, edges=edges), [vector[i] for i in inverse]))
        return ids

    def register(self, source_id, expected_h, raw_map, basis=None, outside=None, provenance=None):
        h, m = map_record(raw_map, expected_h)
        require(orbit_key(h) == orbit_key(primitive(expected_h)[0]), "map/candidate orbit mismatch")
        key = orbit_key(h)
        if key in self.seen:
            self.duplicates.append({"source_id": source_id, "existing_id": self.seen[key]})
            return
        fam = family(h)
        require(fam in ("type1112", "others"), "new record in an allegedly complete existing family")
        ident = "HMEC5-" + fam + "-" + digest(h)[:24]
        stabilizer = sum(tuple(h[i] for i in inverse) == tuple(h) for _, _, inverse in PERMS)
        rec = {"id": ident, "source_id": source_id, "family": fam, "normal": h, "latex": expression(h),
               "normal_sha256": digest(h), "S5_stabilizer_order": stabilizer,
               "S5_orbit_size": 120 // stabilizer, "fixed_sigma_orbit_size": 12 // stabilizer if fam == "type1112" else None}
        m["id"] = ident
        rank = None
        if basis and h == primitive(expected_h)[0]:
            ids = [self.graph(x["graph"], x["vector"]) for x in basis]
            if len(ids) == len(set(ids)) == 50:
                require(all(sum(a * b for a, b in zip(h, self.graphs[g]["vector_numerators"])) == 0 for g in ids), "source saturation")
                rank = {"id": ident, "required_rank": 50, "rank_prime": 1000003, "saturated_graph_ids": ids,
                        "outside_graph_id": self.graph(outside["graph"], outside["vector"]) if outside else None,
                        "source": provenance}
        self.entries[ident] = {"facet": rec, "map": m, "rank": rank, "provenance": provenance}
        self.seen[key] = ident

    def certificate(self, ident, h, c, source):
        require(primitive(c["h"])[0] == primitive(h)[0], "certificate normal binding")
        raw = c.get("validity", c)
        if not isinstance(raw, dict) or ("maps" not in raw and "certificate" not in raw):
            raw = c.get("record", {}).get("validity", c)
        if "maps" not in raw and "certificate" not in raw and "maps" in c:
            raw = c
        require("maps" in raw or "certificate" in raw, "missing explicit multicontraction")
        saturated = c.get("saturated")
        if saturated and not isinstance(saturated[0], dict):
            saturated = None
        if isinstance(c.get("graphs"), dict):
            for g in c["graphs"].values():
                if "graph" in g and "vector" in g:
                    self.graph(g["graph"], g["vector"])
        self.register(ident, h, raw, saturated, c.get("outside") if isinstance(c.get("outside"), dict) else None, source)

    def source_certificate_import(self):
        for root, dbname, sql, kind in (
            (self.ridge, "ridge_search.sqlite", "SELECT id,normal,certificate,sha256 FROM accepted_facets WHERE independent_verified=1", "ridge"),
            (self.old, "ledger.sqlite", "SELECT key,normal,classification_proof,classification_sha256 FROM candidates WHERE classification='FACET'", "1112")):
            db = sqlite3.connect((root / dbname).as_uri() + "?mode=ro", uri=True)
            db.execute("PRAGMA query_only=ON")
            for i, (ident, normal, rel, sha) in enumerate(db.execute(sql), 1):
                path = Path(rel) if Path(rel).is_absolute() else root / rel
                h = json.loads(normal)
                try:
                    c = self.load(path, sha)
                    self.certificate(ident, h, c, {"file": str(path.relative_to(self.source)), "sha256": sha})
                except Exception as e:
                    self.errors.append({"source_id": ident, "source": str(path.relative_to(self.source)), "error": str(e)})
                if i % 1000 == 0:
                    print(f"{kind}: {i} accepted-source records processed; {len(self.entries)} new entries", flush=True)
            db.close()
        path = self.ridge / "imports/R2F001/facet.standard.json"
        c = self.load(path)
        self.certificate("R2F001", c["h"], c, {"file": str(path.relative_to(self.source)), "sha256": file_hash(path)})

    def continuation_import(self):
        ledger = self.load(self.cont / "EFFECTIVE_LEDGER.json")
        wanted = {k: r for k, r in ledger["classification_overrides"].items() if r.get("classification") == "FACET"}
        db = sqlite3.connect((self.old / "ledger.sqlite").as_uri() + "?mode=ro", uri=True)
        for key, rec in list(wanted.items()):
            row = db.execute("SELECT validity_proof,validity_sha256,normal FROM candidates WHERE key=?", (key,)).fetchone()
            if row:
                try:
                    path = self.old / row[0]
                    self.register(key, rec["h"], self.load(path, row[1]), provenance={"file": str(path.relative_to(self.source)), "sha256": row[1]})
                    del wanted[key]
                except Exception:
                    pass
        db.close()
        candidate_paths = collections.defaultdict(set)
        for key, r in wanted.items():
            if "classification_record" in r:
                name = Path(r["classification_record"]["path"]).parent.name
                candidate_paths[self.cont / "coordinator" / name / "CANDIDATES.json"].add(key)
        for path, keys in candidate_paths.items():
            if not path.exists() or path.stat().st_flags & 0x40000000:
                continue
            for row in self.load(path):
                key = row.get("key")
                if key in keys and key in wanted and "validity" in row:
                    try:
                        self.register(key, wanted[key]["h"], row["validity"], provenance={"file": str(path.relative_to(self.source)), "sha256": file_hash(path)})
                        del wanted[key]
                    except Exception:
                        pass
        for key, r in list(wanted.items()):
            binding = r.get("full_map_binding")
            if binding:
                try:
                    path = Path(binding["path"])
                    raw = self.load(path, binding.get("sha256"))
                    if "maps" not in raw:
                        path = path.parent / "FULL_PRODUCT_POSITIVE_MAP.json"
                        raw = self.load(path)
                    self.register(key, r["h"], raw, provenance={"file": str(path.relative_to(self.source)), "sha256": file_hash(path)})
                    del wanted[key]
                except Exception:
                    pass
        self.want = wanted
        for r in self.load(self.cont / "coordinator/RIDGE_ROTATION_20261013/GENERAL_HMEC_FACET_CATALOG_V34.json")["records"]:
            path = Path(r["positive_map"]["path"])
            try:
                self.register(r["key"], r["canonical_h"], self.load(path, r["positive_map"]["sha256"]),
                              provenance={"file": str(path.relative_to(self.source)), "sha256": r["positive_map"]["sha256"]})
            except Exception as e:
                self.errors.append({"source_id": r["key"], "source": str(path.relative_to(self.source)), "error": str(e)})
        print(f"Continuation: {len(wanted)} map bindings still unresolved", flush=True)

    def augment_graph_pool(self):
        table = self.old / "audit/h810_rigidity_20261003/vendor/HMEC5_1112_H810_AND_RIGIDITY_20261002/data/GRAPH_TABLE.json"
        for row in self.load(table):
            self.images(row["graph"], row["vector"], full=False)
        for rec in self.load(self.cont / "ACCEPTED_GRAPH_REGISTRY.json"):
            g = self.load(Path(rec["path"]), rec["sha256"])
            self.images(g["graph"], g["vector"])
        print(f"Existing graph pool: {len(self.graphs)} models after label images", flush=True)

    def select_bases(self):
        pending = [e for e in self.entries.values() if e["rank"] is None or e["rank"]["outside_graph_id"] is None]
        if not pending:
            return
        compiler = shutil.which("clang++") or shutil.which("g++")
        exe = self.audit / "select_bases"
        subprocess.run([compiler, "-O3", "-std=c++17", str(ROOT / "scripts/select_bases.cpp"), "-o", str(exe)], check=True)
        graph_ids = list(self.graphs)
        path = self.audit / "basis_input.tmp"
        with path.open("w") as out:
            out.write(f"{len(graph_ids)} {len(pending)}\n")
            for g in graph_ids:
                out.write(" ".join(map(str, self.graphs[g]["vector_numerators"])) + "\n")
            for e in pending:
                out.write(e["facet"]["id"] + " " + " ".join(map(str, e["facet"]["normal"])) + "\n")
        result = self.audit / "basis_selection.txt"
        with path.open() as inp, result.open("w") as out:
            subprocess.run([str(exe)], stdin=inp, stdout=out, check=True)
        for line in result.read_text().splitlines():
            ident, rank, outside, *indices = line.split()
            if int(rank) == 50 and int(outside) >= 0:
                self.entries[ident]["rank"] = {"id": ident, "required_rank": 50, "rank_prime": 1000003,
                    "saturated_graph_ids": [graph_ids[int(i)] for i in indices], "outside_graph_id": graph_ids[int(outside)],
                    "source": "Independent basis selected from imported graph realizations and their exact label permutations"}
            else:
                self.rank_partial[ident] = {"rank_lower_bound": int(rank), "saturated_graph_ids": [graph_ids[int(i)] for i in indices]}
        path.unlink()

    def save_progress(self):
        sanitized_errors = json.loads(json.dumps(self.errors).replace(str(self.source), "$SOURCE_ROOT"))
        status = {"new_entries_with_validity": len(self.entries), "new_entries_with_rank50": sum(e["rank"] is not None for e in self.entries.values()),
                  "family_counts": dict(collections.Counter(e["facet"]["family"] for e in self.entries.values())),
                  "unresolved_maps": list(self.want), "unresolved_rank": self.rank_partial,
                  "errors": sanitized_errors, "duplicate_records": self.duplicates, "source_files_sha256": self.hashes,
                  "source_mutation": False, "new_family_completeness_claimed": False}
        write_json(self.audit / "PROGRESS.json", status)
        writer = Shards("entries", base=self.audit / "checkpoint")
        for entry in self.entries.values():
            writer.add(entry)
        writer.close()
        writer = Shards("graphs", base=self.audit / "checkpoint")
        for graph in self.graphs.values():
            writer.add(graph)
        writer.close()
        print(json.dumps({k: v for k, v in status.items() if k not in ("duplicate_records", "source_files_sha256", "unresolved_rank", "errors")}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    args = parser.parse_args()
    imp = Importer(args.source_root)
    imp.source_certificate_import()
    imp.continuation_import()
    imp.augment_graph_pool()
    imp.select_bases()
    imp.save_progress()


if __name__ == "__main__":
    main()
