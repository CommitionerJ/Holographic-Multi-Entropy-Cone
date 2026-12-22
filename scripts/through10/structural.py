"""Check the lower bound of four merged terms independently from the sparse proof."""
from common import *
from sparse import modulo_bell,split
import subprocess

G={k:cuts(v["internal"],v["edges"]) for k,v in json.loads((EV/"graphs.json").read_text()).items()}
V=list(range(14,50))
CDE=[p for p in FIX if p[28]==28] # A|BCDE singles out A
require(len(CDE)==6,"CDE")
tests=[{3:1},{4:2,12:1},{4:1,8:2,12:1,14:1,28:1,34:1,39:1,44:2,49:1},
       {8:2,12:1,28:2,32:1,39:1,44:2,49:1},{8:2,12:1,14:2,22:1,34:1,44:2,49:1}]


def signed(d):
    return [d.get(i,0) for i in range(51)]


def one_input(d):
    h=signed(d)
    require(sum(x>0 for x in h)==1 and not any(dot(h,b) for b in D),"one input",d)
    i,=[j for j,x in enumerate(h) if x>0]
    require(all(b[i]>=b[j] for j,x in enumerate(h) if x<0 for b in D),"merge")


def cone(mode,equalities,inequalities):
    data=[[len(equalities),len(inequalities)],*equalities,*inequalities]
    p=subprocess.run(["./cones",mode],input="\n".join(" ".join(map(str,x)) for x in data)+"\n",
                     text=True,stdout=subprocess.PIPE,check=True)
    return [tuple(map(int,x.split())) for x in p.stdout.splitlines()]


def step1():
    pts,pins,_=grid((13,2))
    maps=[]
    for j,default in [(3,0),(12,2)]:
        image=[default]*len(pts)
        for t,i in enumerate(pins):
            image[i]=P[j][t]
        maps.append((j,1,image))
    L=prove([13,2],[1,1],maps)
    require(L==signed({13:1,2:1,3:-1,12:-1}) and not any(dot(L,b) for b in D),"L")
    for i,(t,u) in enumerate(zip(tests,[1,1,2,1,1]),1):
        # h_j=-c_j. G·h=u F(h) after deleting the forbidden quartet.
        r=modulo_bell([v+u*(t.get(j,0)+(j==13)) for j,v in enumerate(G[f"G{i}"])])
        require({j for j,x in enumerate(r) if x}<= {1,7,10,11},"graph F",i,r)
    require({j for j in range(13) if D[1][j] and j not in (1,7,10,11,12)}=={4,5,6,8,9},"AC minus AB")
    # Homogenize q by d; section d=1 vertices are rays of this 12-variable cone with d>0.
    slots=[-1,4,8,14,28,22,32,34,39,44,49]
    rows=[tests[1],{-1:1,4:1,8:1},*tests[2:]]
    rays=cone("table",[],[[-1]+[t.get(j,0) for j in slots] for t in reversed(rows)])
    vertices={r for r in rays if r[0]}
    require({r for r in rays if not r[0]}=={tuple(int(i==j) for i in range(12)) for j in range(1,12)},"recession")
    want={(r,z) for r in vertices for z in ((5,6,9) if r[1] else (None,))}
    n=nm=0
    W=P[12]
    for rec in lines(EV/"tables-57.jsonl"):
        n+=1
        d,z,k,den=map(rec.get,("d","z","z_at","den"))
        m={int(i):w for i,w in rec["masses"].items()}
        want.remove(((d,z,*(m.get(j,0) for j in slots[1:])),k))
        require(set(m)<=set(slots[1:]) and type(den) is int and den>0,"vertex")
        m[2]=d
        if z:
            m[k]=z
        actual=collections.Counter()
        for j,w,y in rec["maps"]:
            nm+=1
            require(type(w) is int and w>0 and len(y)==15 and set(map(int,y))<=set(P[j]) and
                    tuple(int(y[t*3+W[t]]) for t in range(5))==P[j],"table image")
            actual[j]+=w
        require(actual=={j:v*den for j,v in m.items()},"table masses")
        for i,j in itertools.combinations(range(15),2):
            a,b=i//3,j//3
            delta=sum(w*((y[i]!=y[j])-(P[r][a]!=P[r][b])) for r,w,y in rec["maps"])
            require(delta<=den*d*((i%3!=j%3)-(W[a]!=W[b])),"table cost",i,j)
    require(not want,"missing tables")
    return dict(vertices=len(vertices),tables=n,maps=nm,table_pairs=105*n)


def patterns():
    def move(s,t):
        return tuple(sorted(t[j] for j in s))
    six={move((1,7,10,11),p) for p in CDE}
    require(len(six)==6,"quartets")
    sets=[s for n in range(4) for s in itertools.combinations(range(13),n)
          if all(set(s)&set(z) for z in six)]
    reps={(0,11,12):[{}],(9,11,12):[{}],(0,1,12):[{0:2},{1:2},{12:1}],
          (0,1,4):[],(3,6,10):[]}
    for s in [(2,5,7),(2,5,10),(2,6,10)]:
        reps[s]=[{j:2} for j in s]
    require(set(sets)=={move(s,p) for s in reps for p in CDE},"pattern coverage")
    one_input({13:2,2:-1,5:-1,7:-1})
    one_input({3:2,2:-1,1:-1,0:-1})
    bank=[modulo_bell([g[i] for i in p]) for p in CDE for g in G.values()]
    hits=0
    for s,bounds in reps.items():
        for target in bounds:
            require(any(r[50]==0 and r[13]<0 and all(r[i]>=r[13]*target.get(i,0)
                    for i in (*s,*V)) for r in bank),"missing bound",s,target)
            hits+=1
    # Check the local inequalities used in the two-sweep proof.
    for p in P:
        d=lambda i,j:int(p[i]!=p[j])
        for x in (0,1):
            require(d(x,2)-d(2,3)-d(2,4)+d(3,4)<=int(p[x]!=p[2] and p[2] in (p[3],p[4])),"union",p)
        for i,j in [(3,4),(4,3)]:
            for x in [0,1,i]:
                y=2 if x<2 else j
                require(d(x,y)-d(2,j)<=int(p[x]!=p[2]==p[j]),"individual")
    require(all(set(i)&set(j) for i in ((0,1,3),(2,4)) for j in ((0,1,4),(2,3))),"intersection")
    return dict(small_supports=len(sets),patterns=len(reps),lower_bounds=hits)


def row_span(rows,target):
    from fractions import Fraction as F
    pivots={}
    for i,raw in enumerate([*rows,target]):
        v=list(map(F,raw))
        for j,b in pivots.items():
            if v[j]:
                v=[a-v[j]*x for a,x in zip(v,b)]
        if i==len(rows):
            return not any(v)
        if any(v):
            j=next(k for k,x in enumerate(v) if x)
            pivots[j]=[x/v[j] for x in v]


def triples():
    keys=set()
    report={}
    for tag,triple in [("I",[0,1,4]),("T",[3,6,10])]:
        # Direct 41-variable graph upper cone; no elimination of a, b or u,
        # no assumption on the number of active 3u_i=b planes.
        cols=[50,13,*triple,*V]
        bell=[[row[j]*(1 if j in (50,13) else -1) for j in cols] for row in D]
        sub=lambda i,j:[x-y for x,y in zip(bell[i],bell[j])]
        eqs=[sub(i,i+3) for i in (1,2,3)]+[sub(i,0) for i in (7,8,9,3,2,1)]+[bell[0]]
        require(all(row_span(eqs,b) for b in bell),"Bell coverage")
        extra=[]
        if tag=="T":
            for i in range(2,5):
                row=[3*int(j==i)-int(j==1) for j in range(41)]
                require(any(row_span(bell,[G["G2"][p[c]]*(1 if j<2 else -1)-row[j]
                        for j,c in enumerate(cols)]) for p in CDE),"3u_i bound",i)
                extra.append(row)
        rays=cone("triple",eqs,extra)
        group=set()
        for v in rays:
            h=signed({c:v[j]*(1 if j<2 else -1) for j,c in enumerate(cols)})
            require(not any(dot(h,b) for b in D) and min(v)>=0,"triple ray")
            if not v[1] or not v[0]:
                one_input(dict(enumerate(h)))
            else:
                group.add(canon(h))
        print(tag,len(group),flush=True)
        keys.update(group)
        report[tag]=len(group)
    entries,=ev("triples.json")
    raw,certs=entries
    atoms={}
    for i,h,left,maps in raw:
        require(i not in atoms and prove(left,[h[j] for j in left],maps)==h,"triple atom",i)
        atoms[i]=h
    for h,terms in certs:
        keys.remove(tuple(h))
        n=math.lcm(*(d for i,p,u,d in terms))
        require(all(u>0 and d>0 for i,p,u,d in terms),"weights")
        split(h,n,[(i,p,u*(n//d)) for i,p,u,d in terms],atoms)
    require(not keys,"missing split")
    return {**report,"triple_atoms":len(atoms),"triple_splits":len(certs)}


if __name__=="__main__":
    out("structural.json",{**step1(),**patterns(),**triples()})
