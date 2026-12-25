"""Bounded, exact verification of data-only community facet submissions."""
import itertools
import json
import math
import re
from pathlib import Path

from .core import (PARTITIONS, digest, exact_cut, expression, iter_records,
                   modular_rank, require, verify_map)
from .rays import APPLY

SCHEMA = "hmec-facet-submission-v1"
MAX_BYTES = 20 * 1024 * 1024
ROLES = {"discovery", "validity-proof", "graph-witnesses", "independent-verification",
         "software", "curation", "documentation"}
PRIMES = (1000003, 1000033, 1000037)


def integer(value, low, high, label):
    require(type(value) is int and low <= value <= high, label)


def text(value, label, limit=4000):
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit, label)
    require(all(c >= " " or c in "\n\t" for c in value), label + " control character")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def parse_bundle(payload):
    require(len(payload) <= MAX_BYTES, "bundle exceeds 20 MiB; split the submission")
    value = json.loads(payload, object_pairs_hook=unique_object,
                       parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
    require(isinstance(value, dict), "bundle object")
    return value


def check_normal(normal):
    require(isinstance(normal, list) and len(normal) == 51, "51-coordinate normal")
    for c in normal:
        integer(c, -10**9, 10**9, "bounded integer coefficient")
    require(math.gcd(*normal) == 1 and min(normal) < 0 < max(normal), "primitive oriented normal")


def orbit(normal):
    return {op(normal) for op in APPLY}


def family(normal, balanced):
    if not balanced:
        return "others"
    left = [j for j, c in enumerate(normal) if c > 0]
    if left == [50]:
        return "single_Q_702"
    if len(left) == 2 and 50 in left:
        p = PARTITIONS[next(j for j in left if j != 50)]
        sizes = sorted(p.count(b) for b in set(p))
        return {(2, 3): "type32", (1, 2, 2): "type221",
                (1, 1, 1, 2): "type1112"}.get(tuple(sizes), "others")
    return "others"


def check_graph(graph):
    require(isinstance(graph, dict), "graph object")
    bulk = graph["bulk_vertices"]
    integer(bulk, 0, 64, "bulk vertex count")
    den = graph["edge_weight_denominator"]
    integer(den, 1, 10**9, "edge denominator")
    edges = graph["edges"]
    require(isinstance(edges, list) and 0 < len(edges) <= 1024, "edge count")
    pairs = set()
    for edge in edges:
        require(isinstance(edge, list) and len(edge) == 3, "edge triple")
        u, v, w = edge
        integer(u, 0, 4 + bulk, "edge endpoint")
        integer(v, 0, 4 + bulk, "edge endpoint")
        integer(w, 1, 10**12, "positive edge numerator; omit zero edges")
        require(u < v and (u, v) not in pairs, "ordered, unique undirected edge")
        pairs.add((u, v))
    require(edges == sorted(edges), "sorted edges")
    require(math.gcd(den, *(e[2] for e in edges)) == 1, "reduced edge denominator")
    model = {k: graph[k] for k in ("bulk_vertices", "edge_weight_denominator", "edges")}
    sha = digest(model)
    require(graph["id"] == "G-" + sha[:24], "content-addressed graph ID")
    require(graph.get("model_sha256", sha) == sha, "graph model hash")
    vector = graph["vector_numerators"]
    require(isinstance(vector, list) and len(vector) == 51, "51 graph coordinates")
    for x in vector:
        integer(x, 0, 2**60 - 1, "graph vector numerator")
    vd = graph["vector_denominator"]
    integer(vd, 1, 10**9, "vector denominator")
    # Multiplying each row by a positive denominator preserves rank and signs.
    raw = [exact_cut(model, p) for p in PARTITIONS]
    require(all(a * vd == b * den for a, b in zip(raw, vector)), "exact graph vector mismatch")
    return raw


def check_map_budget(normal, cert):
    require(isinstance(cert, dict), "validity map object")
    left = cert["left"]
    require(isinstance(left, list) and 0 < len(left) <= 8, "LHS support limit")
    for j in left:
        integer(j, 0, 50, "LHS coordinate")
    size = math.prod(max(PARTITIONS[j]) + 1 for j in left)
    require(size <= 625, "full-product domain limit; request a reviewed larger-budget verifier")
    domain = cert["domain"]
    require(isinstance(domain, list) and len(domain) == size, "full-product domain size")
    for point in domain:
        require(isinstance(point, list) and len(point) == len(left), "domain point")
        require(all(type(x) is int for x in point), "integer domain labels")
    maps = cert["maps"]
    require(isinstance(maps, list) and 0 < len(maps) <= 1024, "scalar map count")
    require(size * (size - 1) // 2 * len(maps) <= 10000000, "exact all-pairs work budget")
    for m in maps:
        require(isinstance(m, dict), "scalar map object")
        weight = m["weight"]
        require(isinstance(weight, list) and len(weight) == 2, "rational map weight")
        for x in weight:
            integer(x, 1, 10**9, "positive bounded map weight")
    return verify_map(normal, cert, balanced=False)


class Catalogue:
    def __init__(self, root):
        self.normals = {}
        self.ids = {}
        for f in iter_records(root, "facets"):
            normal = tuple(f["normal"])
            self.normals[normal] = f["id"]
            self.ids[f["id"]] = normal
        self.graphs = {g["id"]: g for g in iter_records(root, "graphs")}
        self.checked_graphs = {}

    def known(self, images):
        return {self.normals[v] for v in images if v in self.normals}

    def register(self, bundle, prefix):
        """Register already-accepted base data, without executing or trusting its code."""
        for g in bundle["graphs"]:
            require(g["id"] not in self.graphs or self.graphs[g["id"]] == g, "graph ID collision")
            self.graphs[g["id"]] = g
        for f in bundle["facets"]:
            if f["kind"] == "new-facet":
                self.normals[tuple(f["normal"])] = prefix + "/" + f["local_id"]


def verify_bundle(bundle, catalogue):
    require(bundle["schema"] == SCHEMA, "submission schema")
    require(bundle["labels"] == list("ABCDE"), "five labels including purifier")
    require(bundle["license"] == "MIT", "MIT contribution license")
    require(bundle["completeness_claimed"] is False, "completeness needs separate reviewed proof")
    text(bundle["title"], "title", 200)
    text(bundle["provenance"], "discovery/proof provenance", 16000)
    contributors = bundle["contributors"]
    require(isinstance(contributors, list) and 0 < len(contributors) <= 100, "contributors")
    people = set()
    for person in contributors:
        text(person["name"], "contributor name", 200)
        handle = person["github"]
        require(isinstance(handle, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", handle), "GitHub handle")
        require(handle.lower() not in people, "duplicate contributor")
        people.add(handle.lower())
        roles = person["roles"]
        require(isinstance(roles, list) and roles and set(roles) <= ROLES, "contributor roles")
    facets, graphs = bundle["facets"], bundle["graphs"]
    require(isinstance(facets, list) and 0 < len(facets) <= 100, "1 to 100 facets per bundle")
    require(isinstance(graphs, list) and len(graphs) <= 2000, "shared graph pool limit")
    local_graphs = {}
    for g in graphs:
        require(isinstance(g, dict) and isinstance(g.get("id"), str), "graph identity")
        key = g["id"]
        require(key not in local_graphs, "duplicate submitted graph")
        require(key not in catalogue.graphs, "reuse existing graph ID instead of duplicating its model")
        local_graphs[key] = g
    used_graphs, ids, keys, receipts = set(), set(), set(), []

    def resolve(key):
        require(isinstance(key, str) and re.fullmatch(r"G-[0-9a-f]{24}", key), "graph reference")
        require(key in local_graphs or key in catalogue.graphs, "missing graph: " + key)
        used_graphs.add(key)
        if key not in catalogue.checked_graphs:
            catalogue.checked_graphs[key] = check_graph(local_graphs.get(key, catalogue.graphs.get(key)))
        return catalogue.checked_graphs[key]

    for f in facets:
        identifier = f["local_id"]
        require(isinstance(identifier, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", identifier), "local facet ID")
        require(identifier not in ids, "duplicate local facet ID")
        ids.add(identifier)
        h = f["normal"]
        check_normal(h)
        require(f["latex"] == expression(h), "LaTeX must match the normal exactly")
        credits = f["contributors"]
        require(isinstance(credits, list) and credits and all(isinstance(x, str) and x.lower() in people for x in credits), "facet contributor references")
        images = orbit(h)
        key = min(images)
        require(key not in keys, "permutation duplicate inside bundle")
        keys.add(key)
        existing = catalogue.known(images)
        kind = f["kind"]
        if kind == "new-facet":
            require(not existing, "known orbit, not a new facet: " + ", ".join(sorted(existing)))
        else:
            require(kind == "evidence-update", "facet submission kind")
            require(f["existing_facet_id"] in existing, "evidence update must identify an existing orbit")
        bell = [sum(c * (p[a] != p[b]) for c, p in zip(h, PARTITIONS))
                for a, b in itertools.combinations(range(5), 2)]
        require(type(f["bell_balanced"]) is bool and f["bell_balanced"] == (not any(bell)), "Bell-balance flag")
        require(f["family"] == family(h, f["bell_balanced"]), "derived sign family")
        pairs = check_map_budget(h, f["validity_map"])
        tight = f["tight_graphs"]
        require(isinstance(tight, list) and len(tight) == 50 and all(isinstance(x, str) for x in tight), "exactly 50 tight graph references")
        require(len(set(tight)) == 50, "50 distinct tight graphs")
        rows = [resolve(g) for g in tight]
        require(all(sum(a*b for a, b in zip(h, row)) == 0 for row in rows), "exact saturation")
        ranks = {str(p): modular_rank(rows, p) for p in PRIMES}
        require(max(ranks.values()) == 50, "no nonzero rank-50 modular minor; not certified")
        outside = resolve(f["outside_graph"])
        slack = sum(a*b for a, b in zip(h, outside))
        require(slack > 0, "strictly positive outside slack")
        receipts.append({"local_id": identifier, "kind": kind, "normal_sha256": digest(h),
                         "family": f["family"], "orbit_size": len(images), "bell_response": bell,
                         "all_domain_pairs": pairs, "modular_ranks": ranks,
                         "rational_rank": 50, "ambient_dimension": 51,
                         "outside_slack_numerator": slack, "status": "FACET_VERIFIED_EXACTLY"})
    require(set(local_graphs) <= used_graphs, "unused submitted graphs")
    return {"status": "PASS", "schema": SCHEMA, "bundle_sha256": digest(bundle),
            "new_facet_orbits": sum(f["kind"] == "new-facet" for f in facets),
            "evidence_updates": sum(f["kind"] == "evidence-update" for f in facets),
            "unique_graphs_recomputed": len(used_graphs), "facets": receipts,
            "completeness_proved": False}


def accepted_bundles(root):
    return sorted((Path(root) / "contributions").glob("*/bundle.json"))
