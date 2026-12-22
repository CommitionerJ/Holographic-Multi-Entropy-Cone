"""Independent primitives: no imports from the submission, handoff or database."""
import collections, functools, gzip, hashlib, itertools, json, lzma, math
from pathlib import Path
from operator import itemgetter
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data/n=5"
PROOF = DB / "type1112/through-10"
EV = PROOF / "evidence"


def require(ok, *detail):
    if not ok:
        raise ValueError(detail)


def digest(x):
    return hashlib.sha256(json.dumps(x, separators=(',', ':'), sort_keys=True).encode()).hexdigest()


def lines(path):
    opener = {'.gz':gzip.open, '.xz':lzma.open}.get(path.suffix,open)
    with opener(path,'rt') as f:
        yield from map(json.loads, f)


def ev(name):
    return list(lines(EV/(name+".xz")))


def out(path, result):
    Path(path).write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(result, flush=True)


def rgs(x):
    rename = {t:i for i,t in enumerate(dict.fromkeys(x))}
    return tuple(map(rename.get, x))


P = sorted({rgs(x) for x in itertools.product(range(5),repeat=5) if len(set(x))>1})
require(len(P)==51 and P[13]==(0,0,1,2,3) and P[50]==tuple(range(5)), "partitions")
require(json.loads((DB/"coordinates.json").read_text())["partitions"] == list(map(list,P)), "order")
pairs = list(itertools.combinations(range(5),2))
D = [[int(p[i]!=p[j]) for p in P] for i,j in pairs]
S5 = [tuple(P.index(rgs(tuple(p[i] for i in perm))) for p in P)
      for perm in itertools.permutations(range(5))]
FIX = [t for t in S5 if t[13]==13]
ACTIONS = list(itemgetter(*t) for t in S5)
SUB = list(itemgetter(*t) for t in FIX)
require(len(set(S5))==120 and len(FIX)==12,"S5")


def canon(h):
    return min(f(h) for f in SUB)


def dot(h,v):
    return sum(x*y for x,y in zip(h,v,strict=True))


def cuts(n,edges):
    """Eliminate all internal labels with 51 boundary scenarios in a batch.
    Unused labels can be merged into a used label at non-increasing cost.
    """
    require(type(n) is int and n>=0 and all(0<=i<j<5+n and w>0
        and all(type(t) is int for t in (i,j,w)) for i,j,w in edges), "edge data")
    require(sum(w for i,j,w in edges)<2**55, "overflow")
    a=np.array(P)
    vals=np.arange(5)
    base=np.zeros(51,dtype=np.int64)
    costs={(i,):np.zeros((51,5),dtype=np.int64) for i in range(5,5+n)}
    for u,v,w in edges:
        if v<5:
            base+=w*(a[:,u]!=a[:,v])
        elif u<5:
            costs[v,]+=w*(a[:,u,None]!=vals)
        else:
            costs[u,v]=costs.get((u,v),0)+w*(vals[:,None]!=vals)[None,:,:]
    while costs:
        adj=collections.defaultdict(set)
        for scope in costs:
            for i in scope:
                adj[i].update(scope)
        x=min(adj,key=lambda i:(len(adj[i]),i))
        group=tuple(sorted(adj[x]-{x}))
        require(len(group)<=7,"table budget",n)
        joint=0
        for scope in list(costs):
            if x in scope:
                src=costs.pop(scope)
                joint=joint+np.moveaxis(src,scope.index(x)+1,-1).reshape(
                    (src.shape[0],)+tuple(5 if i in scope else 1 for i in group)+(5,))
        reduced=joint.min(-1)
        if group:
            costs[group]=costs.get(group,0)+reduced
        else:
            base+=reduced
    return base.tolist()


@functools.lru_cache(maxsize=50000)
def packed(colors):
    # One base-2^64 digit per pair. The bound in prove() excludes carries.
    return int.from_bytes(b''.join((b'\1' if x!=y else b'\0')+b'\0'*7
                                   for x,y in itertools.combinations(colors,2)),'little')


@functools.lru_cache(None)
def grid(left):
    require(len(set(left))==len(left)>0 and all(type(j) is int and 0<=j<51 for j in left),"inputs")
    pts=list(itertools.product(*(range(max(P[i])+1) for i in left)))
    pins=[pts.index(tuple(P[i][t] for i in left)) for t in range(5)]
    return pts,pins,[packed(t) for t in zip(*pts)]


def prove(left,cost,maps):
    """Reconstruct the signed normal from an integer mass certificate."""
    pts,pins,delta=grid(tuple(left))
    require(len(left)==len(cost) and max(cost)>0 and all(type(a) is int and a>=0 for a in cost),"costs")
    h=[0]*51
    for i,c in zip(left,cost):
        h[i]=c
    load=total=0
    for r,w,word in maps:
        require(type(r) is int and 0<=r<51 and type(w) is int and w>0 and r not in left,"map index")
        colors=tuple(map(int,word)) if type(word) is str else tuple(word)
        require(len(colors)==len(pts) and all(type(x) is int and 0<=x<=max(P[r]) for x in colors),"color")
        require(tuple(colors[j] for j in pins)==P[r],"pin")
        total+=w
        load+=w*packed(colors)
        h[r]-=w
    if max(sum(cost),total)>=2**63:
        # A few auxiliary certificates have weights beyond int64. Do not pack.
        for i,j in itertools.combinations(range(len(pts)),2):
            rhs=sum(w for _,w,y in maps if y[i]!=y[j])
            lhs=sum(w for w,a,b in zip(cost,pts[i],pts[j]) if a!=b)
            require(rhs<=lhs,"large-weight pair",i,j)
        return h
    size=math.comb(len(pts),2)
    guard=((1<<(64*size))-1)//((1<<64)-1)<<63
    require(((guard+dot(cost,delta)-load)&guard)==guard,"contraction",left)
    return h
