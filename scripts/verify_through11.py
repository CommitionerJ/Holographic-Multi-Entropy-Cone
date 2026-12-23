"""Replay the eleven-term extension after the ray, facet and through-ten checks."""
from collections import Counter
import functools
import itertools
import json
import lzma
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from hmec.core import ROOT, file_hash, iter_records, require

SOURCE = ROOT / "scripts/through11"
DATA = ROOT / "data/n=5/type1112/through-11"
FINGERPRINT = "f490a1db8f05686c73295d0e3f6238cc325e279c129ef98b6d63c90831f0bb9f"
sys.path.insert(0, str(ROOT / "scripts/through10"))
from common import (ACTIONS, D, FIX, P, S5, SUB, canon, cuts, digest, dot, ev, grid,
                    np, packed, prove)
from sparse import conditions, modulo_bell


def read(name):
    with lzma.open(DATA / (name + ".json.xz"), "rt") as stream:
        return json.load(stream)


def splits(name):
    with lzma.open(DATA / (name + ".txt.xz"), "rt") as stream:
        for line in stream:
            yield list(map(int, line.split()))


POINTS, PINS, _ = grid((50, 13))
EDGES = [(i, j) for i, j in itertools.combinations(range(20), 2)
         if sum(x != y for x, y in zip(POINTS[i], POINTS[j])) == 1]


def words(r):
    # Intersect the allowed colors on every forced terminal path through a point.
    p = P[r]
    choices = []
    for i, b in POINTS:
        group = {p[j] for j in range(5) if P[13][j] == b}
        choices.append(sorted({p[i]} | (group if len(group) == 1 else set())))
    return itertools.product(*choices)


def grid_cuts(grids):
    require(len(grids) == 31 and len(EDGES) == 70, "grid tests")
    weights = []
    for w in grids:
        require(len(w) == 70 and all(type(x) is int and x >= 0 for x in w)
                and sum(w) < 1000000, "grid weights")
        costs = Counter(dict(zip(EDGES, w)))
        penalty = sum(w) + 1
        for z, (i, b) in enumerate(POINTS):
            if P[13][i] != b:
                for j in range(5):
                    if P[13][j] == b:
                        costs[tuple(sorted((PINS[i], z)))] += penalty
                        costs[tuple(sorted((z, PINS[j])))] += penalty
        require(set(costs) == set(EDGES), "path outside grid")
        weights.append([costs[e] for e in EDGES])
    w = np.asarray(weights, dtype=np.int64).T
    values = []
    for r in range(51):
        colors = np.asarray(list(words(r)), dtype=np.int8)
        require(np.all(colors[:, PINS] == P[r]), "pinned terminals")
        crossing = np.column_stack([colors[:, i] != colors[:, j] for i, j in EDGES])
        values.append((crossing @ w).min(axis=0))
    return np.asarray(values).T.tolist()


def enumerate_sections(tmp, compiler):
    tests = read("tests")
    rows = {}
    def insert(v):
        x = modulo_bell(v)
        d = math.gcd(*x)
        require(d > 0, "zero test")
        for action in SUB:
            rows[tuple(t//d for t in action(x))] = None

    require(len(tests["models"]) == 1748, "graph models")
    for n, edges in tests["models"]:
        insert(cuts(n, edges))
    require(len(rows) == 18601, "base graph rows")
    for v in grid_cuts(tests["grids"]):
        insert(v)
    require(len(rows) == 18727, "augmented graph rows")
    exe = tmp / "dd11"
    subprocess.run([compiler, "-O3", "-std=c++17", "-pthread", "-UNDEBUG", SOURCE / "dd11.cpp",
                    "-o", exe], check=True)
    output = tmp / "normals.txt"
    with tempfile.TemporaryFile(mode="w+t") as stream:
        for row in [*FIX, *D, *conditions()]:
            print(*row, file=stream)
        print(len(rows), file=stream)
        np.savetxt(stream, list(rows), fmt="%d")
        stream.seek(0)
        subprocess.run([exe, str(min(10, os.cpu_count() or 1)), output], stdin=stream, check=True)
    require(file_hash(output) == FINGERPRINT, "ordered eleven-term sweep")
    return np.loadtxt(output, dtype=np.int32)


def dictionary(facets):
    # F and R refer only to complete prior stages, never to unclassified DD rows.
    seeds = list(iter_records(ROOT, "ray-hmeis"))
    images, ten = ev("sparse-images"), ev("sparse-atoms")
    atoms = []
    for kind, index in read("sources"):
        require(type(index) is int and index >= 0, "atom index")
        if kind == "F":
            h = facets[index]["normal"]
        elif kind == "R":
            h = seeds[index]["normal"]
        else:
            require(kind == "T", "atom source")
            left, cost, z = ten[index]
            h = prove(left, cost, [(images[j][0], a, images[j][1])
                                   for j, a in zip(z[::2], z[1::2], strict=True)])
        d = math.gcd(*h)
        require(d > 0 and all(dot(row, h) == 0 for row in D), "balanced atom")
        atoms.append(tuple(x//d for x in h))
    require(len(atoms) == len(set(atoms)) == 21487, "atom census")
    return atoms


def rotation(h, direction, minus, plus):
    require(len(direction) == 51 and all(type(x) is int for x in direction), "rotation direction")
    sides = []
    for sign, (a, d, outputs, weights, assignments) in [(-1, minus), (1, plus)]:
        require(type(a) is type(d) is int and min(a, d) > 0, "rotation mass")
        v = [sign*x for x in direction]
        left = [50, 13] + [j for j, x in enumerate(v) if x > 0 and not h[j]]
        g = [d*x + a*y for x, y in zip(h, v, strict=True)]
        maps = list(zip(outputs, weights, assignments, strict=True))
        require(prove(left, [g[j] for j in left], maps) == g and all(dot(row, g) == 0 for row in D),
                "rotation certificate")
        require(g[50] > 0 and any(x*h[50] != y*g[50] for x, y in zip(g, h)), "parallel side")
        sides.append((a, d, g))
        packed.cache_clear()
    (a, d, x), (b, e, y) = sides
    require([b*p+a*q for p, q in zip(x, y)] == [(b*d+a*e)*t for t in h], "rotation identity")


def classify(H, facets, short):
    require(H.shape == (645446, 51) and np.all(np.gcd.reduce(H, axis=1) == 1) and
            not (H.astype(np.int64) @ np.array(D).T).any(), "primitive balanced normals")
    require(np.all((H[:, 13] > 0) & (H[:, 50] > 0)) and np.all((H > 0).sum(1) == 2), "signs")
    rhs = (H < 0).sum(1)
    k = (H[:, 14:50] < 0).sum(1)
    small = (rhs <= 10) & (k <= 6)
    require(small.sum() == 99223 and digest(H[small].tolist()) ==
            short["enumeration"]["ordered_normals_sha256"], "through-ten agreement")
    eleven = [f for f in facets if f["family"] == "type1112" and sum(x<0 for x in f["normal"]) == 11]
    require(all([j for j, x in enumerate(f["normal"]) if x > 0] == [13, 50] for f in eleven), "fixed AB")
    keys = {canon(f["normal"]) for f in eleven}
    require(len(keys) == len(eleven) == 1551 and sum(f["number"] >= 73286 for f in eleven) == 382,
            "eleven-term facet list")
    # 1: inherited validity, 2: facet, 3: direct split, 4: valid only, 5: three-input, 6: rotation
    status = np.zeros(len(H), dtype=np.int8)
    status[small] = 1
    for i in np.flatnonzero(rhs == 11):
        if tuple(H[i]) in keys:
            status[i] = 2
    require((status == 2).sum() == len(keys), "every listed facet occurs")
    atoms = dictionary(facets)
    library = read("library")
    pair_words = [(r, x) for r in range(51) if r not in (13, 50) for x in words(r)]
    require(len(pair_words) == 67792, "two-input dictionary")

    @functools.lru_cache(100000)
    def atom(j):
        return [(t, x) for t, x in enumerate(ACTIONS[j%120](atoms[j//120])) if x]

    def split(h, d, terms, r=None):
        require(d > 0 and len(terms)%2 == 0, "split header")
        res = [d*a for a in h]
        maps = []
        strict = False
        left = [50, 13] if r is None else [50, 13, r]
        for j, w in zip(terms[::2], terms[1::2]):
            require(w > 0, "positive mass")
            if j >= 0:
                g = atom(j)
                b = next((x for t, x in g if t == 50), 0)
                for t, x in g:
                    res[t] -= w*x
                    strict |= h[50]*x != b*h[t]
                if b and len(g) != sum(bool(z) for z in h):
                    strict = True
            elif -j <= len(pair_words):
                s, x = pair_words[-1-j]
                if r is not None:
                    x = [u for u in x for _ in range(max(P[r])+1)]
                maps.append((s, w, x))
            else:
                require(r is not None, "third input missing")
                s, x = library[str(r)][-1-j-len(pair_words)]
                maps.append((s, w, x))
        if any(res) or maps:
            require(prove(left, [res[j] for j in left], maps) == res, "residual map")
        return 3 if strict else 4

    for d, *terms, i in splits("steps"):
        require(0 <= i < len(H) and not status[i], "duplicate or invalid target")
        status[i] = split(H[i].tolist(), d, terms)
    require(np.all(status), "capped validity gap")
    print("All 645446 capped directions valid; checking strict decompositions", flush=True)
    for p, r, d, *terms, i in splits("three"):
        require(0 <= i < len(H) and status[i] == 4 and rhs[i] == 11 and 0 <= p < 120 and
                S5[p] in FIX and 0 <= r < 50 and r != 13, "three-input target")
        h = ACTIONS[p](H[i].tolist())
        require(not h[r] and split(h, d, terms, r) == 3, "three-input split")
        status[i] = 5
    for i, direction, minus, plus in read("rotations"):
        require(type(i) is int and 0 <= i < len(H) and status[i] == 4 and rhs[i] == 11, "rotation target")
        rotation(H[i].tolist(), direction, minus, plus)
        status[i] = 6
    totals = [int((status[rhs == 11] == j).sum()) for j in (2, 3, 5, 6)]
    require(totals == [1551, 502234, 3052, 74] and sum(totals) == int((rhs == 11).sum()),
            "incomplete classification")
    classes = {str(j):int(((k == j) & (status == 2)).sum()) for j in range(4, 8)}
    require(classes == {"4":4, "5":165, "6":937, "7":445}, "eleven-term supports")
    return dict(strict_directions=len(H), sections=201024, graph_rows=18727, by_rhs=np.bincount(rhs).tolist(),
                ordered_sweep_sha256=FINGERPRINT, inherited_validity=99223, extra_short_validity=39312,
                facets_11=totals[0], facets_11_by_separating_terms=classes, labeled_11=sum(f["S5_orbit_size"] for f in eleven),
                direct=totals[1], three_input=totals[2], rotations=totals[3], nonfacets_11=sum(totals[1:]),
                pending_11=0, exact_facets_through11=1922, unrestricted_type1112_complete=False)


def verify_through11(facets, compiler, catalogue, short):
    scope = catalogue["type1112_complete_subclass"]
    require(scope == dict(max_distinct_rhs_terms=11, orbits=1922, by_rhs={"7":1,"8":8,"9":52,"10":310,"11":1551},
                          proof="type1112/through-11/PROOF.md"), "scope")
    with tempfile.TemporaryDirectory() as tmp:
        result = classify(enumerate_sections(Path(tmp), compiler), facets, short)
    files = [Path(__file__), SOURCE / "dd11.cpp", DATA / "PROOF.md", *DATA.glob("*.xz")]
    result["sha256"] = {str(p.relative_to(ROOT)): file_hash(p) for p in sorted(files)}
    return result
