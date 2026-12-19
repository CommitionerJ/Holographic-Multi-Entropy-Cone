#!/usr/bin/env python3
"""Read-only migration from the research archive into this standalone repository."""
import argparse
import collections
import gzip
import hashlib
import itertools
import json
import math
from pathlib import Path
import sqlite3
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hmec.core import (PARTITIONS as P, canonical_bytes, digest, entropy, expression,
                       file_hash, read_json, require, write_json)


class Shards:
    def __init__(self, name, base=None, first_record=0):
        self.name, self.rows, self.index, self.count = name, [], [], first_record
        self.first_record = first_record
        self.base = Path(base) if base is not None else ROOT / "data" / "n=5"
        (self.base / (name + "-shards")).mkdir(parents=True, exist_ok=True)

    def add(self, row):
        self.rows.append(row)
        if len(self.rows) == 1000:
            self.flush()

    def flush(self):
        if not self.rows:
            return
        rel = f"{self.name}-shards/{len(self.index):04d}.jsonl.gz"
        payload = b"".join(canonical_bytes(r) + b"\n" for r in self.rows)
        compressed = gzip.compress(payload, compresslevel=9, mtime=0)
        require(len(compressed) < 16 * 1024 * 1024, "shard size")
        (self.base / rel).write_bytes(compressed)
        self.index.append({"path": rel, "first_record": self.count, "records": len(self.rows),
                           "bytes": len(compressed), "sha256": hashlib.sha256(compressed).hexdigest(),
                           "uncompressed_sha256": hashlib.sha256(payload).hexdigest()})
        self.count += len(self.rows)
        self.rows = []

    def close(self):
        self.flush()
        write_json(self.base / (self.name + ".json"),
                   {"format": "hmec-jsonl-gzip-v1", "records": self.count - self.first_record, "shards": self.index})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    args = parser.parse_args()
    source = args.source_root.resolve()
    recovery = source / "702-32-221 recover"
    started = time.monotonic()
    snapshots = {}

    def load(path):
        require(not path.stat().st_flags & 0x40000000, f"cloud placeholder: {path.name}")
        snapshots[str(path.relative_to(source))] = file_hash(path)
        return read_json(path)

    db_path = recovery / "evidence/facet_evidence.sqlite"
    database = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)
    database.execute("PRAGMA query_only=ON")
    database.execute("BEGIN")
    snapshots[str(db_path.relative_to(source))] = file_hash(db_path)
    facets, by_source, normals = [], {}, {}
    map_shards = Shards("maps")
    counts = collections.Counter()
    expression_dir = ROOT / "data/n=5/expressions"
    expression_dir.mkdir(parents=True, exist_ok=True)
    for family in ("single_Q_702", "type32", "type221"):
        path = recovery / "maps" / (family + ".jsonl.gz")
        snapshots[str(path.relative_to(source))] = file_hash(path)
        with gzip.open(path, "rt") as stream, (expression_dir / (family + ".tex")).open("w") as tex:
            tex.write("% One facet orbit representative per line; IDs bind every certificate.\n")
            for line in stream:
                raw = json.loads(line)
                normal = raw["normal"]
                require(math.gcd(*normal) == 1 and tuple(normal) not in normals, "duplicate/nonprimitive normal")
                ident = "HMEC5-" + family + "-" + digest(normal)[:24]
                number = len(facets)
                r = {"id": ident, "number": number, "source_id": raw["id"], "family": family,
                     "normal": normal, "latex": expression(normal), "map_record": number,
                     "rank_record": number, "normal_sha256": digest(normal)}
                require(r["latex"] == raw["latex"], "expression conversion")
                facets.append(r)
                normals[tuple(normal)] = r
                by_source[(family, raw["id"])] = r
                map_shards.add({"id": ident, **{k: raw[k] for k in ("left", "domain", "maps")}})
                tex.write(r["latex"] + " % " + ident + "\n")
                counts[family] += 1
    map_shards.close()
    require(dict(counts) == {"single_Q_702": 702, "type32": 23, "type221": 49639}, "family counts")
    print("Imported all 50,364 expressions and maps", flush=True)

    graphs, graph_lookup, raw_cache, rank_certs = {}, {}, {}, {}
    old_p = sorted(P, key=lambda p: (max(p), p))
    old_to_new = [old_p.index(p) for p in P]

    def convert(vector, order):
        return [vector[order.index(p)] for p in P] if order is not P else list(vector)

    def add_graph(g, vector=None, order=P):
        vector = convert(g["vector"] if vector is None else vector, order)
        require(len(vector) == 51 and all(type(x) is int for x in vector), "integer graph vector")
        denominator = g.get("edge_weight_denominator", 1)
        require(type(denominator) is int and denominator == 1, "this import expects integer-weight sources")
        raw_key = (denominator, tuple(tuple(e) for e in g["edges"]))
        if raw_key in raw_cache:
            ident = raw_cache[raw_key]
            require(graphs[ident]["vector_numerators"] == vector, "inconsistent repeated graph vector")
            return ident
        edges = collections.Counter()
        for u, v, w in g["edges"]:
            require(all(type(x) is int for x in (u, v, w)) and w >= 0 and u != v and
                    0 <= u < 5 + g["bulk_vertices"] and 0 <= v < 5 + g["bulk_vertices"], "source graph")
            if w:
                edges[tuple(sorted((u, v)))] += w
        active = sorted({v for uv in edges for v in uv if v >= 5})
        rename = {v: i + 5 for i, v in enumerate(active)}
        model = {"bulk_vertices": len(active), "edge_weight_denominator": denominator,
                 "edges": sorted([rename.get(u, u), rename.get(v, v), w] for (u, v), w in edges.items())}
        full = digest(model)
        ident = "G-" + full[:24]
        record = {"id": ident, **model, "model_sha256": full,
                  "vector_numerators": vector, "vector_denominator": 1}
        if ident in graphs:
            require(graphs[ident] == record, "graph ID collision or inconsistent vector")
        graphs[ident] = record
        raw_cache[raw_key] = ident
        graph_lookup[tuple(vector)] = ident
        return ident

    def put_rank(facet, ids, outside=None, origin=None):
        require(len(ids) == 50 and len(set(ids)) == 50, "50 distinct graph witnesses")
        h = facet["normal"]
        require(all(sum(a * b for a, b in zip(h, graphs[g]["vector_numerators"])) == 0 for g in ids),
                "witness not saturated in target frame")
        rank_certs[facet["id"]] = {"id": facet["id"], "saturated_graph_ids": ids,
                                    "outside_graph_id": outside, "rank_prime": 1000003,
                                    "required_rank": 50, "source": origin}

    old_graphs = load(recovery / "evidence/single_Q_original_graphs.json.gz")
    single_ids = [add_graph(g, order=old_p) for g in old_graphs]
    for ident, raw in database.execute("SELECT id,payload FROM records WHERE family='single_Q_702'"):
        record = json.loads(zlib.decompress(raw))
        target = by_source[("single_Q_702", ident)]
        require(convert(record["normal"], old_p) == target["normal"], "single-Q normal frame")
        put_rank(target, [single_ids[i] for i in record["witness_graphs"]], origin="single-Q frozen witnesses")

    for count, (ident, source_name, raw, sha) in enumerate(database.execute(
            "SELECT id,source,payload,sha256 FROM records WHERE family='type221' AND source!='original_validity_certificate'"), 1):
        payload = zlib.decompress(raw)
        require(hashlib.sha256(payload).hexdigest() == sha, "source payload digest")
        c = json.loads(payload)
        facet = by_source[("type221", ident)]
        require(c["h"] == facet["normal"], "type221 normal frame")
        ids = [add_graph(s["graph"], s["vector"]) for s in c["saturated"]]
        outside = add_graph(c["outside"]["graph"], c["outside"]["vector"])
        put_rank(facet, ids, outside, {"archive_payload_sha256": sha,
                                      "kind": "accepted" if source_name.startswith("independently") else "legacy"})
        if count % 10000 == 0:
            print(f"Imported {count} type221 rank certificates; {len(graphs)} shared graphs", flush=True)

    for ident, raw in database.execute("SELECT id,payload FROM records WHERE family='type32'"):
        r = json.loads(zlib.decompress(raw))
        rel = r["proof"].get("facet_certificate")
        if rel:
            c = load(source / "HMEC5_32_COMPLETE_ENUM_20260928" / rel)
            facet = by_source[("type32", ident)]
            require(c["h"] == facet["normal"], "type32 normal frame")
            ids = [add_graph(s["graph"], s["vector"]) for s in c["saturated"]]
            outside = add_graph(c["outside"]["graph"], c["outside"]["vector"])
            put_rank(facet, ids, outside, "type32 frozen rank certificate")

    # Resolve historical KNOWN records through explicit relabeling of earlier certificates.
    earlier = []
    two_root = source / "HMEC5_TWO_LHS_20260928"
    require(load(two_root / "coordinates.json")["partitions"] == [list(p) for p in P], "two-LHS coordinate order")
    two_graphs = load(two_root / "certificates/graphs.json.gz")
    two_ids = {}
    for name, g in two_graphs.items():
        if g["kind"] == "bell":
            model = {"bulk_vertices": 0, "edges": [g["pair"] + [1]]}
        else:
            m, weights = g["hubs"], g["weights"]
            edges = [[i, 5 + r, weights[5 * r + i]] for r in range(m) for i in range(5)]
            edges += [[5 + u, 5 + v, weights[5 * m + j]]
                      for j, (u, v) in enumerate(itertools.combinations(range(m), 2))]
            model = {"bulk_vertices": m, "edges": edges}
        two_ids[name] = add_graph(model, g["vector"])
    for c in load(two_root / "certificates/facets.json.gz"):
        earlier.append((c["h"], [two_ids[g] for g in c["saturated_graph_ids"]]))

    pilot = load(source / "HMEC5_Balanced_Ridge_Pilot_20260928/NEW_FACET_CERTIFICATE_BUNDLE.json.gz")
    pilot_p = [tuple(p) for p in pilot["partitions"]]
    for g in pilot["graphs"].values():
        add_graph(g, order=pilot_p)
    for c in pilot["certificates"]:
        vectors = [convert(v, pilot_p) for v in c["witness_vectors"]]
        if all(tuple(v) in graph_lookup for v in vectors):
            earlier.append((convert(c["normal"], pilot_p), [graph_lookup[tuple(v)] for v in vectors]))

    def permutation_columns(perm):
        columns = []
        for p in P:
            moved = [0] * 5
            for i in range(5):
                moved[perm[i]] = p[i]
            labels = {}
            canonical = tuple(labels.setdefault(x, len(labels)) for x in moved)
            columns.append(P.index(canonical))
        return columns

    permutations = [(perm, permutation_columns(perm)) for perm in itertools.permutations(range(5))]
    orbit_keys = set()
    for facet in facets:
        h = facet["normal"]
        sigma = {"single_Q_702": None, "type32": 2, "type221": 9}[facet["family"]]
        relevant = [(perm, cols) for perm, cols in permutations if sigma is None or cols[sigma] == sigma]
        orbit = []
        for _, cols in relevant:
            moved = [0] * 51
            for j, value in enumerate(h):
                moved[cols[j]] = value
            orbit.append(tuple(moved))
        stabilizer = sum(v == tuple(h) for v in orbit)
        key = (facet["family"], min(orbit))
        require(key not in orbit_keys, "duplicate symmetry orbit")
        orbit_keys.add(key)
        facet["S5_stabilizer_order"] = stabilizer
        facet["S5_orbit_size"] = 120 // stabilizer
        facet["fixed_sigma_orbit_size"] = len(relevant) // stabilizer
    unresolved = {tuple(f["normal"]): f for f in facets if f["id"] not in rank_certs}
    for normal, ids in earlier:
        for perm, columns in permutations:
            moved = [0] * 51
            for j, value in enumerate(normal):
                moved[columns[j]] = value
            target = unresolved.get(tuple(moved))
            if target is None:
                continue
            target_ids = []
            for ident in ids:
                g = graphs[ident]
                edges = [[perm[u] if u < 5 else u, perm[v] if v < 5 else v, w] for u, v, w in g["edges"]]
                vector = [0] * 51
                for j, value in enumerate(g["vector_numerators"]):
                    vector[columns[j]] = value
                target_ids.append(add_graph({"bulk_vertices": g["bulk_vertices"], "edges": edges}, vector))
            put_rank(target, target_ids, origin={"kind": "earlier certificate relabeling", "terminal_permutation": perm})
            del unresolved[tuple(moved)]

    if unresolved:
        import numpy as np
        pool_ids = list(graphs)
        pool = np.array([graphs[g]["vector_numerators"] for g in pool_ids], dtype=np.int64)
        prime = 1000003
        for normal, facet in list(unresolved.items()):
            require(max(map(abs, normal)) * int(pool.max()) * 51 < 2 ** 62, "dot safety")
            candidates = np.flatnonzero(pool @ np.array(normal, dtype=np.int64) == 0)
            basis, chosen = {}, []
            for i in candidates:
                v = pool[i].copy() % prime
                for pivot, b in sorted(basis.items()):
                    v = (v - v[pivot] * b) % prime
                nonzero = np.flatnonzero(v)
                if not len(nonzero):
                    continue
                pivot = int(nonzero[0])
                basis[pivot] = v * pow(int(v[pivot]), -1, prime) % prime
                chosen.append(pool_ids[i])
                if len(chosen) == 50:
                    put_rank(facet, chosen, origin="independent basis selected from shared imported graph pool")
                    del unresolved[normal]
                    break
        print("Unresolved historical rank certificates:", len(unresolved), flush=True)

    # An outside graph is necessary for an ambient dimension certificate.
    star = add_graph({"bulk_vertices": 1, "edges": [[i, 5, 1] for i in range(5)]},
                     [5 - max(p.count(b) for b in set(p)) for p in P])
    for f in facets:
        c = rank_certs.get(f["id"])
        if c is None:
            continue
        h = f["normal"]
        outside = c["outside_graph_id"]
        if outside is None:
            candidates = itertools.chain([star], graphs)
            outside = next((g for g in candidates if sum(a * b for a, b in zip(h, graphs[g]["vector_numerators"])) > 0), None)
        require(outside is not None, "missing positive-slack graph")
        require(sum(a * b for a, b in zip(h, graphs[outside]["vector_numerators"])) > 0, "outside slack")
        c["outside_graph_id"] = outside

    for name, records in (("facets", facets), ("rank-certificates", [rank_certs.get(f["id"],
            {"id": f["id"], "status": "MISSING_LOCAL_RANK_CERTIFICATE"}) for f in facets]),
            ("graphs", sorted(graphs.values(), key=lambda g: g["id"]))):
        writer = Shards(name)
        for record in records:
            writer.add(record)
        writer.close()
    write_json(ROOT / "data/n=5/coordinates.json", {"n": 5, "labels": list("ABCDE"),
        "includes_purifier": True, "partitions": P, "dimension": 51, "Bell_rank": 10,
        "balanced_normal_dimension": 41, "Q_index": 50, "type32_sigma": 2, "type221_sigma": 9,
        "normal_convention": "LHS minus RHS >= 0", "ordering": "lexicographic restricted-growth strings",
        "latex": [entropy(p) for p in P]})
    for filename in ("type32_five.json", "type221_ninety_one.json"):
        write_json(ROOT / "data/n=5/constraints" / filename, load(recovery / "constraints" / filename))

    def sanitize(value):
        if isinstance(value, str):
            return value.replace(str(source), "$SOURCE_ROOT")
        if isinstance(value, dict):
            return {k.replace(str(source), "$SOURCE_ROOT"): sanitize(v) for k, v in value.items()}
        if isinstance(value, list):
            return [sanitize(v) for v in value]
        return value

    for filename in ("32_STATUS.json", "32_ENUMERATION_CERTIFICATE.json", "32_independent_replay.json",
                     "221_MODEL_STATUS.json", "221_CLASSIFICATION_COMPLETE.json", "221_FINAL_ACCEPTANCE.json",
                     "221_O91_EQUALS_PGRAPH.json", "221_RELEASE_REVIEW.json"):
        path = recovery / "provenance" / filename
        if path.exists():
            original = load(path)
            write_json(ROOT / "provenance" / filename, {"original_sha256": file_hash(path),
                       "transformation": "absolute workspace prefix replaced by $SOURCE_ROOT; historical receipt, not fresh replay",
                       "receipt": sanitize(original)})
    history = recovery / "RUN_HISTORY.log"
    if history.exists():
        content = history.read_text().replace(str(source), "$SOURCE_ROOT")
        (ROOT / "provenance/RUN_HISTORY.log").write_text(content)
        snapshots[str(history.relative_to(source))] = file_hash(history)
    write_json(ROOT / "audit/IMPORT.json", {"status": "IMPORTED" if not unresolved else "IMPORTED_WITH_GAPS",
        "counts": dict(counts), "total": len(facets), "graphs": len(graphs), "rank_certificates": len(rank_certs),
        "missing_rank_certificates": [f["id"] for f in unresolved.values()],
        "graph_bulk_histogram": dict(sorted(collections.Counter(g["bulk_vertices"] for g in graphs.values()).items())),
        "source_files_sha256": snapshots, "seconds": time.monotonic() - started,
        "source_mutation": False, "full_completeness_search_replayed": False})
    database.close()
    print(json.dumps({"counts": dict(counts), "graphs": len(graphs), "rank_certificates": len(rank_certs),
                      "missing": len(unresolved), "seconds": time.monotonic() - started}), flush=True)


if __name__ == "__main__":
    main()
