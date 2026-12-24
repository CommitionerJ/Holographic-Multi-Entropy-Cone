"""Independently check all mixed bases against every catalogued ray permutation."""
import hashlib
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from hmec.core import file_hash, iter_records, require, write_json
from hmec.rays import PULLBACK
from hmec.witnesses import WitnessIndex


def primitive(v):
    g = math.gcd(*v)
    require(g > 0, "dependent basis")
    return [x//g for x in v]


def kernel(rows):
    """Integer echelon form, then one integer null direction per free column."""
    pivots = {}
    for row in rows:
        v = row[:]
        for j,b in pivots.items():
            if v[j]:
                v = primitive([b[j]*x-v[j]*y for x,y in zip(v,b)])
        pivots[next(i for i,x in enumerate(v) if x)] = v
    basis = []
    for free in sorted(set(range(51))-pivots.keys()):
        u = [int(j==free) for j in range(51)]
        for j,b in reversed(pivots.items()):
            d = -sum(x*y for x,y in zip(u,b))
            if d:
                u = [x*b[j] for x in u]
                u[j] = d
                u = primitive(u)
        require(all(sum(x*y for x,y in zip(u,v))==0 for v in rows), "kernel")
        basis.append(u)
    return basis


def main():
    witnesses = WitnessIndex(ROOT)
    ranks, normals, tests = [], [], []
    for f,r in zip(iter_records(ROOT,"facets"),iter_records(ROOT,"rank-certificates"),strict=True):
        refs = [t for t in r["saturated_refs"] if t>=0]
        require(f["id"]==r["id"] and r["outside_ref"]>=0, "binding or outside")
        ranks.append(len(refs))
        if len(refs)<50:
            normals.append(f["normal"])
            rows=[witnesses.graph(t)["vector_numerators"] for t in refs]
            tests.append(kernel(rows))
    require(len(tests)==908 and len(ranks)==126549, "census")
    v = np.array([r["vector"] for r in iter_records(ROOT,"rays")], dtype=np.int64)
    # All products and all possible partial sums are exactly representable.
    bound = int(v.max()) * max(sum(map(abs,h)) for h in normals)
    require(0 <= v.min() and bound < 2**53, "exact binary64 dot bound")
    null_bound = int(v.max()) * max(sum(map(abs,u)) for test in tests for u in test)
    require(null_bound < 2**63, "exact integer dot bound")
    checks = [np.asarray(t,dtype=np.int64).T for t in tests]
    print("Null spaces checked; dot bounds", bound, null_bound, flush=True)
    h = np.array(normals,dtype=np.float64)
    permutations = np.asarray(PULLBACK)
    for start in range(0,len(v),64):
        block = v[start:start+64,permutations].reshape(-1,51)
        slacks = h @ block.astype(np.float64).T
        require(slacks.min()>=0, "negative slack")
        for i,row in enumerate(slacks):
            tight = np.flatnonzero(row==0)
            if tight.size:
                require(not (block[tight] @ checks[i]).any(), "unused independent ray: "+str(i))
        if start%4096==0:
            print("Checked",min(start+64,len(v)),"orbits",flush=True)
    def sha(data):
        return hashlib.sha256("".join(f"{n}\n" for n in data).encode("ascii")).hexdigest()
    root = ROOT/"data/n=5"
    out = dict(status="PASS", compared_facets=len(ranks), mixed_bases=len(tests),
               ray_orbits=len(v), permutations=len(permutations), slack_bound=bound,
               integer_kernel_bound=null_bound, ray_slots=sum(ranks),
               ray_rank_sha256=dict(baseline=sha(ranks[:73668]),additions=sha(ranks[73668:])),
               input_index_sha256={n:file_hash(root/(n+".json")) for n in
                   ("facets","rays","graphs","graph-ray-links","rank-certificates")},
               checker_sha256=file_hash(Path(__file__)),
               meaning="For each mixed basis, every tight catalogued ray is in the span of its selected rays. "
                       "All-ray bases already have rank 50 by the rank receipt. Counts hashed as decimal lines.")
    write_json(ROOT/"audit/V04_CROSSCHECK.json",out)
    print(out)


if __name__=="__main__":
    main()
