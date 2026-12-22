"""Five-label orbit and compressed HMEI conventions. No discovery inputs."""
import hashlib
import itertools
import math
from operator import itemgetter
from .core import PARTITIONS, digest, expression, get_record, iter_records, require

PERMS = tuple(itertools.permutations(range(5)))
LEGACY = sorted(PARTITIONS, key=lambda p: (max(p), p))
FROM_LEGACY = itemgetter(*(LEGACY.index(p) for p in PARTITIONS))


def normalize(p):
    labels = {}
    return tuple(labels.setdefault(a, len(labels)) for a in p)


# perm[i] is the destination of old terminal i. Pull back a requested partition.
PULLBACK = tuple(tuple(PARTITIONS.index(normalize(p[i] for i in perm)) for p in PARTITIONS)
                 for perm in PERMS)
APPLY = tuple(itemgetter(*indices) for indices in PULLBACK)
OLD_IMAGES = tuple(itemgetter(*(indices[PARTITIONS.index(p)] for p in LEGACY)) for indices in PULLBACK)


def canonical(vector):
    require(len(vector) == 51 and all(type(x) is int and x >= 0 for x in vector), "ray coordinates")
    scale = math.gcd(*vector)
    require(scale > 0, "zero ray")
    primitive = [v // scale for v in vector]
    images = [f(primitive) for f in OLD_IMAGES]
    best = min(images)
    key = hashlib.sha256(",".join(map(str, best)).encode("ascii")).hexdigest()[:20]
    return ({"id": key, "vector": list(FROM_LEGACY(best)), "orbit_size": len(set(images))},
            images.index(best), scale)


def transform_graph(graph, permutation, numerator=1, denominator=1):
    require(type(permutation) is int and 0 <= permutation < 120, "permutation index")
    require(all(type(x) is int and x > 0 for x in (numerator, denominator)), "positive scale")
    labels = PERMS[permutation] + tuple(range(5, 5 + graph["bulk_vertices"]))
    edges = []
    for u, v, w in graph["edges"]:
        a, b = sorted((labels[u], labels[v]))
        edges.append([a, b, w * numerator])
    den = graph["edge_weight_denominator"] * denominator
    common = math.gcd(den, *(w for _, _, w in edges))
    return {"bulk_vertices": graph["bulk_vertices"], "edge_weight_denominator": den // common,
            "edges": sorted([a, b, w // common] for a, b, w in edges)}


def model_kind(graph):
    """Split repeated terminal colors back into pinned leaves before testing for cycles."""
    edges = graph["edges"]
    if any(v < 5 for u, v, w in edges):
        return "bell" if len(edges) == 1 else "general"
    components = {i: i for i in range(5, 5 + graph["bulk_vertices"])}
    colors = []
    for u, v, _ in edges:
        if u < 5:
            colors.append(u)
            continue
        a, b = components[u], components[v]
        if a == b:
            return "bulk_cycle"
        components = {i: a if c == b else c for i, c in components.items()}
    if len(set(components.values())) != 1:
        return "forest"
    return "simple_tree" if len(colors) == len(set(colors)) else "non_simple_tree"


def decode_hmei(code, seeds):
    require(type(code) is int and 0 <= code < 120 * len(seeds), "HMEI reference")
    seed, k = divmod(code, 120)
    return list(APPLY[k](seeds[seed]["normal"]))


def find_ray(root, identifier):
    for row in iter_records(root, "rays"):
        if identifier in (row["id"], row.get("f385_id"), row.get("loop_id")):
            return row
    raise KeyError(identifier)


def relabel_map(cert, k):
    """Transport a full-product proof, including the induced block alphabets."""
    forward = {old: new for new, old in enumerate(PULLBACK[k])}
    labels = [{p[i]: PARTITIONS[forward[j]][t] for i, t in enumerate(PERMS[k])}
              for j, p in enumerate(PARTITIONS)]
    left = [forward[j] for j in cert["left"]]
    points = [tuple(labels[j][x] for j, x in zip(cert["left"], point, strict=True))
              for point in cert["domain"]]
    order = sorted(range(len(points)), key=points.__getitem__)
    maps = []
    for m in cert["maps"]:
        j = m["rho"]
        maps.append({"rho": forward[j], "weight": m["weight"],
                     "assignment": [labels[j][m["assignment"][i]] for i in order]})
    return {"left": left, "domain": [list(points[i]) for i in order], "maps": maps}


def expand_ray(root, ray):
    graph = get_record(root, "ray-graphs", ray["graph_record"])
    require(graph["id"] == ray["id"], "ray graph binding")
    seeds = list(iter_records(root, "ray-hmeis"))
    supports, proofs = [], {}
    for code in ray["hmeis"]:
        normal = decode_hmei(code, seeds)
        seed, k = divmod(code, 120)
        s = seeds[seed]
        if seed not in proofs:
            if s["kind"] == "facet":
                proofs[seed] = get_record(root, "maps", s["map_record"])
                require(proofs[seed]["id"] == s["facet_id"], "support map ID")
            else:
                proofs[seed] = s["certificate"]
        supports.append({"seed": seed, "permutation": PERMS[k], "normal": normal, "latex": expression(normal),
                         "source": s.get("facet_id", s["kind"]), "certificate": relabel_map(proofs[seed], k)})
    return {**ray, "graph": graph, "supports": supports}


def linked_vector(ray, link):
    require(link["ray_id"] == ray["id"], "ray link ID")
    k, scale = link["permutation"], link["scale"]
    require(type(k) is int and 0 <= k < 120 and type(scale) is int and scale > 0, "ray link transform")
    return [x * scale for x in APPLY[k](ray["vector"])]


def resolve_graph(root, witness, link):
    """A ray realization of the same vector need not have the original topology."""
    require(link["id"] == witness["id"], "witness link ID")
    ray = get_record(root, "rays", link["ray_record"])
    graph = get_record(root, "ray-graphs", ray["graph_record"])
    require(graph["id"] == ray["id"], "ray graph binding")
    vector = linked_vector(ray, link)
    require(vector == witness["vector_numerators"] and witness["vector_denominator"] == 1, "witness vector")
    model = transform_graph(graph, link["permutation"], link["scale"])
    return {**model, "id": "G-" + digest(model)[:24], "model_sha256": digest(model),
            "vector_numerators": vector, "vector_denominator": 1,
            "witness_id": witness["id"], "ray_ref": link}
