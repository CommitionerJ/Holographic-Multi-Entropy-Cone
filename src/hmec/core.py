"""Exact conventions and certificate checks, independent of discovery code."""
import gzip
import hashlib
import itertools
import json
import math
from fractions import Fraction
from pathlib import Path


def partitions(prefix=(0,)):
    if len(prefix) == 5:
        if max(prefix):
            yield prefix
        return
    for value in range(max(prefix) + 2):
        yield from partitions(prefix + (value,))


PARTITIONS = tuple(partitions())
Q = 50
ROOT = Path(__file__).resolve().parents[2]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def digest(value):
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_hash(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    with (gzip.open(path, "rt") if str(path).endswith(".gz") else Path(path).open()) as stream:
        return json.load(stream)


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=True) + "\n")
    temporary.replace(path)


def entropy(partition):
    blocks = sorted(("".join("ABCDE"[i] for i in range(5) if partition[i] == b)
                     for b in range(max(partition) + 1)), key=lambda x: (len(x), x))
    if len(blocks) == 5:
        return "S^5"
    if len(blocks) == 2:
        return "S_{" + blocks[0] + "}"
    return "S^{" + str(len(blocks)) + "}(" + ":".join(blocks) + ")"


def expression(normal):
    def side(sign):
        indices = sorted((j for j, c in enumerate(normal) if sign * c > 0),
                         key=lambda j: (j != Q, j))
        return " + ".join(("" if abs(normal[j]) == 1 else str(abs(normal[j])) + " ")
                          + entropy(PARTITIONS[j]) for j in indices) or "0"
    return side(1) + " \\ge " + side(-1)


def verify_map(normal, certificate, *, balanced=True):
    require(len(normal) == 51 and all(type(x) is int for x in normal), "integer normal")
    require(math.gcd(*normal) == 1, "primitive normal")
    left = certificate["left"]
    require(len(left) == len(set(left)) and set(left) == {j for j, c in enumerate(normal) if c > 0},
            "positive support")
    domain = list(itertools.product(*(range(max(PARTITIONS[j]) + 1) for j in left)))
    require(certificate["domain"] == [list(x) for x in domain], "full product domain")
    pins = [domain.index(tuple(PARTITIONS[j][t] for j in left)) for t in range(5)]
    masses = [Fraction(0) for _ in range(51)]
    weighted = []
    for item in certificate["maps"]:
        rho, image, weight = item["rho"], item["assignment"], item["weight"]
        require(type(rho) is int and 0 <= rho < 51 and normal[rho] < 0, "RHS coordinate")
        require(len(weight) == 2 and all(type(v) is int for v in weight) and weight[1] > 0,
                "positive-denominator rational weight")
        w = Fraction(*weight)
        require(w > 0, "positive map weight")
        require(len(image) == len(domain), "complete map image")
        require(all(type(x) is int and 0 <= x <= max(PARTITIONS[rho]) for x in image), "output alphabet")
        require(all(image[pins[t]] == PARTITIONS[rho][t] for t in range(5)), "terminal pins")
        masses[rho] += w
        weighted.append((w, image))
    require(all(masses[j] == max(0, -normal[j]) for j in range(51)), "RHS coefficient masses")
    denominator = math.lcm(*(w.denominator for w, _ in weighted))
    weighted = [(int(w * denominator), image) for w, image in weighted]
    for a, b in itertools.combinations(range(len(domain)), 2):
        lhs = denominator * sum(normal[j] * (domain[a][k] != domain[b][k]) for k, j in enumerate(left))
        rhs = sum(w for w, image in weighted if image[a] != image[b])
        require(rhs <= lhs, f"contraction fails on domain pair {a},{b}: {rhs}>{lhs}")
    if balanced:
        for a, b in itertools.combinations(range(5), 2):
            require(sum(c * (p[a] != p[b]) for c, p in zip(normal, PARTITIONS)) == 0, "Bell balance")
    return len(domain) * (len(domain) - 1) // 2


def modular_rank(rows, prime=1000003):
    basis = {}
    for row in rows:
        v = [int(x) % prime for x in row]
        for pivot, b in sorted(basis.items()):
            if v[pivot]:
                scale = v[pivot]
                v = [(x - scale * y) % prime for x, y in zip(v, b)]
        pivot = next((j for j, x in enumerate(v) if x), None)
        if pivot is not None:
            inverse = pow(v[pivot], -1, prime)
            basis[pivot] = [(x * inverse) % prime for x in v]
    return len(basis)


def brute_cut(graph, partition):
    """Reference exhaustive edge-cost oracle for small graphs."""
    q = max(partition) + 1
    require(q ** graph["bulk_vertices"] <= 2000000, "reference brute-force budget exceeded")
    return min(sum(w for u, v, w in graph["edges"] if labels[u] != labels[v])
               for bulk in itertools.product(range(q), repeat=graph["bulk_vertices"])
               for labels in [partition + bulk])


def exact_cut(graph, partition, max_entries=2000000):
    """Integer min-sum variable elimination; never a relaxation or float oracle.

    Each factor is an exact conditional cost. Eliminating v replaces the sum
    of all factors containing v by its minimum over every label of v.
    """
    import numpy as np
    bulk, edges = graph["bulk_vertices"], graph["edges"]
    q = max(partition) + 1
    require(0 <= sum(w for _, _, w in edges) < 2 ** 60, "int64 cost safety bound")
    factors = []
    unary = {v: np.zeros(q, dtype=np.int64) for v in range(5, 5 + bulk)}
    constant = 0
    labels = np.arange(q)
    for u, v, w in edges:
        require(type(w) is int and w >= 0 and 0 <= u < v < 5 + bulk, "graph edge")
        if v < 5:
            constant += w * (partition[u] != partition[v])
        elif u < 5:
            unary[v] += w * (labels != partition[u])
        else:
            factors.append(((u, v), (labels[:, None] != labels[None, :]).astype(np.int64) * w))
    factors.extend(((v,), costs) for v, costs in unary.items())
    remaining = set(unary)
    while remaining:
        def scope(v):
            return set().union(*(set(s) for s, _ in factors if v in s))
        v = min(remaining, key=lambda v: (len(scope(v)), v))
        joint_scope = tuple(sorted(scope(v)))
        require(q ** len(joint_scope) <= max_entries, "exact elimination table budget exceeded")
        joint = np.zeros((q,) * len(joint_scope), dtype=np.int64)
        selected = [(s, a) for s, a in factors if v in s]
        factors = [(s, a) for s, a in factors if v not in s]
        for s, a in selected:
            joint += a.reshape(tuple(q if j in s else 1 for j in joint_scope))
        reduced = joint.min(axis=joint_scope.index(v))
        new_scope = tuple(j for j in joint_scope if j != v)
        if new_scope:
            factors.append((new_scope, reduced))
        else:
            constant += int(reduced)
        remaining.remove(v)
    require(not factors, "uneliminated factor")
    return constant


def iter_records(root, collection):
    base = Path(root) / "data" / "n=5"
    path = base / (collection + ".json")
    index = read_json(path)
    base = path.parent
    for shard in index["shards"]:
        path = base / shard["path"]
        with gzip.open(path, "rt") as stream:
            for line in stream:
                yield json.loads(line)


def find_facet(root, identifier):
    for item in iter_records(root, "facets"):
        if identifier in (item["id"], item["source_id"]):
            return item
    raise KeyError(identifier)


def get_record(root, collection, number):
    base = Path(root) / "data" / "n=5"
    path = base / (collection + ".json")
    index = read_json(path)
    shard = next((s for s in index["shards"] if s["first_record"] <= number < s["first_record"] + s["records"]), None)
    if not shard:
        raise KeyError(number)
    with gzip.open(path.parent / shard["path"], "rt") as stream:
        for i, line in enumerate(stream, shard["first_record"]):
            if i == number:
                return json.loads(line)
    raise KeyError(number)
