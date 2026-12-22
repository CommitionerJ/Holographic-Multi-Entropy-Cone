"""Re-enumerate six-sets and the projected cones, then reconstruct every split."""
from common import *
import subprocess


def modulo_bell(v):
    # Normalize on Q and all single-pair merges except AB.
    coeff=[0]*10
    for j,d in enumerate(D):
        if j:
            i,=[i for i,p in enumerate(P) if max(p)==3 and not d[i]]
            coeff[j]=v[50]-v[i]
    coeff[0]=v[50]-sum(coeff)
    return [x-dot(coeff,t) for x,t in zip(v,zip(*D))]


def conditions():
    trio=(2,3,4)
    join=lambda p,a,b:int(p[a]==p[b])
    tests=[[join(p,0,i)-join(p,1,i) for p in P] for i in trio]
    require(all(not any(modulo_bell([0]*14+t[14:50]+[0])) for t in tests),"balance restrictions")
    for i,j in itertools.permutations(trio,2):
        star=cuts(1,[[0,5,2],[1,5,2],[i,5,1],[j,5,3]])
        r=[join(p,0,j)+join(p,i,j)-join(p,0,i) for p in P]
        # The star slack is the indicated expression on V modulo the Bell rows.
        require(not any(modulo_bell([a+(b if 14<=k<50 else 0)
                                     for k,(a,b) in enumerate(zip(star,r))])),"star",i,j)
        tests.append(r)
    J=[r for r in range(14,50) if all(P[r][i] not in P[r][:2] for i in trio)]
    require(J==[44,45,48,49] and all(min(t[j] for j in J)>=0 for t in tests[3:]),"padding")
    require(all(t[14]+t[28]==0 for t in tests[:3]) and all(t[14]+t[28]>=0 for t in tests[3:]),"J-only")
    return tests


def enumerate_sections():
    G=[cuts(max(v for u,v,w in edges)-4,edges) for edges in ev("sparse-graphs")]
    rows=[]
    for i,k in ev("sparse-rows"):
        require(0<=i<len(G) and 0<=k<120,"row")
        rows.append(ACTIONS[k](G[i]))
    sections=ev("sparse-sections")
    inputs=[*FIX,*D,*conditions(),[len(rows)],*rows,[len(sections)]]
    for s,ids in sections:
        require(s==sorted(set(s)) and len(s)==6 and 14<=s[0]<=s[-1]<=49 and
                all(0<=j<len(rows) for j in ids),"section")
        inputs.append([*s,len(ids),*ids])
    text="\n".join(" ".join(map(str,x)) for x in inputs)+"\n"
    p=subprocess.run(["./cones","sparse"],input=text,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    print("independent DD",p.returncode,p.stderr,flush=True)
    p.check_returncode()
    counts=list(map(int,p.stderr.split()))
    rays=[tuple(map(int,line.split())) for line in p.stdout.splitlines()]
    require(len(rays)==counts[-1] and sorted(set(rays))==rays,"strict orbits")
    for r in rays:
        require(len(r)==51 and math.gcd(*r)==1 and r[50]>0 and r[13]>0 and sum(x>0 for x in r)==2
                and sum(x<0 for x in r)<=10 and not any(dot(r,b) for b in D) and canon(r)==r,"strict",r)
    return rays,dict(supports=sum(counts[1:6:2]),excluded_equations=[counts[0],counts[1]],
                     excluded_stars=counts[2:4],admitted=counts[4:6],one_input=counts[6],
                     strict_before_dedup=counts[7],strict_orbits=counts[8],graphs=len(G),cuts=len(rows),
                     sections=len(sections),total_cut_uses=sum(len(ids) for s,ids in sections),
                     ordered_normals_sha256=digest(rays))


def split(h,n,terms,atoms):
    require(type(n) is int and n>0 and len(terms)>=2,"coefficient")
    residual=[-n*x for x in h]
    nonparallel=False
    for i,p,w in terms:
        require(type(i) is int and type(p) is int and 0<=p<120 and type(w) is int and w>0,"summand")
        g=ACTIONS[p](atoms[i])
        for j,x in enumerate(g):
            residual[j]+=w*x
            if not nonparallel and x*h[50]!=h[j]*g[50]:
                nonparallel=True
    require(not any(residual) and nonparallel,"split failed",h)


if __name__=="__main__":
    rays,report=enumerate_sections()
    images=ev("sparse-images")
    atoms={}
    zeros=wide=pairs_checked=0
    for i,(left,cost,z) in enumerate(ev("sparse-atoms")):
        require(len(z)%2==0 and all(0<=k<len(images) for k in z[::2]),"images")
        maps=[(images[k][0],w,images[k][1]) for k,w in zip(z[::2],z[1::2])]
        atoms[i]=prove(left,cost,maps)
        zeros+=0 in cost
        wide+=max(sum(cost),sum(z[1::2]))>=2**63
        pairs_checked+=math.comb(len(grid(tuple(left))[0]),2)
    print("atoms",len(atoms),flush=True)
    indices=set()
    for k,n,z in ev("sparse-splits"):
        require(type(k) is int and k not in indices and 0<=k<len(rays) and len(z)%3==0,"split index",k)
        indices.add(k)
        split(rays[k],n,list(zip(z[::3],z[1::3],z[2::3])),atoms)
    survivors={h for k,h in enumerate(rays) if k not in indices}
    proven=json.loads(Path("verified_short.json").read_text())
    require(len(survivors)==len(proven) and survivors==set(map(tuple,proven.values())),"survivor difference")
    out("sparse.json",{**report,"atoms":len(atoms),"zero_cost_inputs":zeros,"big_weight_atoms":wide,
        "pairs_checked":pairs_checked,"nontrivial_splits":len(indices),"surviving_facets":len(survivors),
        "survivors_by_rhs":collections.Counter(sum(v<0 for v in h) for h in survivors)})
