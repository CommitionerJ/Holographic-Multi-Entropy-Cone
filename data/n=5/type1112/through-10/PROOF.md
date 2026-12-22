# type1112 is complete through ten right-hand terms

> External submission, HMEC5-type1112-ER-12.21. The first-person statements
> below belong to the submitter. This local edition uses the independent
> [repository replay](../../../../docs/type1112-proof.md), not the submitter's
> programs. Run `python3 scripts/verify_database.py --stage through10` from
> the repository root. [Def] uses the [database conventions](../../../../docs/data-format.md).

*I relied heavily on AI to produce this proof. Every result was checked by computer and audited by more than one AI system. It has not yet been reviewed by a human expert. The framework, the definitions and the proof standard are those of Xin-Xiang Ju's document "Definitions and the Exact Validity Oracle", called [Def] below.*

## 1. Statement

All conventions are those of [Def]: the 51 partitions in restricted-growth order, graphs with nonnegative real weights and any internal vertices, $C$ the conic hull of the graph vectors $s_G$, the Bell matrix $D$, and terms counted after cancellation. Write $\rho$ also for the unit vector $e_\rho$, let $\sigma=AB{:}C{:}D{:}E$ (index 13) and $Q=S^5$ (index 50), and consider

$$h=aQ+b\sigma-\sum_{\rho\in U\cup V}c_\rho\,\rho,\qquad a,b>0,\quad c_\rho\ge 0,\quad Dh=0. \tag{1}$$

$U=\{0,\dots,12\}$ holds the partitions other than $\sigma$ with $A,B$ in one block ("merged"), and $V=\{14,\dots,49\}$ those separating $A$ from $B$. A *type1112 facet* is a normal (1) that is valid ($h\cdot s_G\ge0$ for every $G$) and whose tight graph vectors span dimension 50. Let $m$ and $k$ be the numbers of positive $c_\rho$ in $U$ and in $V$.

**Theorem 1.** Every type1112 facet has $m\ge4$. (There is no assumption on $k$.)

**Theorem 2.** Up to terminal permutations there are exactly **371** type1112 facets with $k+m\le10$: 1, 8, 52 and 310 with 7, 8, 9 and 10 right-hand terms, and none with fewer. They are listed in `list-371.csv`.

Nothing is claimed about more than ten terms, or about left sides other than $aQ+b\sigma$.

**Three facts used throughout.**

* **(Split)** If $h=\sum_i w_ig_i$ with $w_i>0$, all $g_i$ valid and some $g_i$ not parallel to $h$, then $h$ is not a facet. Every graph tight for $h$ is tight for each $g_i$, so the tight vectors satisfy two independent equations.
* **(One input)** If $Dg=0$ and $g$ has exactly one positive term $\alpha$, then $g$ is valid. Bell balance on the pairs joined by $\alpha$ forces every right-hand partition to be a coarsening of $\alpha$, and merging blocks is a contraction.
* **(Contraction)** Pinned maps on the full product with the pair inequality prove validity ([Def], sections 3 and 4; only sufficiency is used).

For $e\ne AB$ let $\lambda_e$ be the total $V$-mass of partitions joining the pair $e$. The Bell equations read
$$a=\sum_Vc_\rho,\qquad \sum_{\rho\in U}D_{e,\rho}\,c_\rho=b+\lambda_e\quad(e\neq AB),\qquad\text{so } \lambda_{Ai}=\lambda_{Bi}=:\lambda_i\ \ (i=C,D,E). \tag{2}$$

## 2. Proof of Theorem 1

Name twelve of the thirteen merged partitions, with $\{i,j,l\}=\{C,D,E\}$; indices are in the order $i=C,D,E$. The thirteenth is $I_0=AB{:}CDE$ (index 8).

| | blocks | indices | | blocks | indices |
|---|---|---|---|---|---|
| $I_i$ | $i\,:\,ABjl$ | 4, 1, 0 | $P_i$ | $ABi\,:\,jl$ | 2, 5, 7 |
| $W_i$ | $AB:i:jl$ | 12, 11, 9 | $T_i$ | $ABi:j:l$ | 3, 6, 10 |

The inequality $L_C=\sigma+P_C-T_C-W_C\ge0$ is valid: on the $4\times2$ records of $\sigma\times P_C$ use the pins at the four terminal records, and elsewhere the $ABC$ colour of $T_C$ and the $DE$ colour of $W_C$.

**Step 1. If $c_1=c_7=c_{10}=c_{11}=0$, then $h$ is not a facet.** These are the masses of $I_D,P_E,T_E,W_D$. Five explicit graphs $G_1,\dots,G_5$ have, on the whole space $Dh=0$, slack equal to $u_jF_j+(\text{a fixed combination of }c_1,c_7,c_{10},c_{11})$ with $u=(1,1,2,1,1)$ and

$$\begin{aligned}F_1&=c_3-b,\qquad F_2=2c_4+c_{12}-b,\\ F_3&=c_4+2c_8+c_{12}+c_{14}+c_{28}+c_{34}+c_{39}+2c_{44}+c_{49}-b,\\ F_4&=2c_8+c_{12}+2c_{28}+c_{32}+c_{39}+2c_{44}+c_{49}-b,\\ F_5&=2c_8+c_{12}+2c_{14}+c_{22}+c_{34}+2c_{44}+c_{49}-b.\end{aligned}$$

The combination vanishes here, so a valid $h$ has $F_1,\dots,F_5\ge0$. Put $g=h-bL_C$ and $d=b-c_{12}$. Then
$$g=aQ+d\,W_C-(c_3-b)T_C-(c_2+b)P_C-(\text{the other right-hand terms of }h).$$
$L_C$ has no $Q$ term, so it is enough, by (Split), to prove that $g$ is valid. If $d\le0$ this is (One input). Let $d>0$. Use the 15 records $(y,H)$, with $y$ a terminal and $H$ a block of $W_C$, and start every map at $f^0_\rho(y,H)=\rho(y)$. By Bell balance of $g$ the base maps cost exactly $a[y\ne y']+d[W_C(y)\ne W_C(y')]$. It therefore suffices to change the maps, at fixed pins, so that the total cost changes by

$$\Delta\big((y,H),(y',H')\big)\le d\big([H\ne H']-[W_C(y)\neq W_C(y')]\big)\quad\text{on every pair of records.}\tag{3}$$

The unknown $a$ has disappeared. The mass at $T_C$ is $c_3-b=F_1\ge0$. The mass at $P_C$ is $c_2+b\ge d$; use $d$ of it. Let $z=c_5+c_6+c_9$. Row $AC$ minus row $AB$ of $Dg=0$ gives $c_4+c_8+z\ge d$. Together with $F_2,\dots,F_5\ge0$, with $c_{12}$ moved to the right, this says that the eleven masses $q=(z,c_4,c_8,c_{14},c_{28},c_{22},c_{32},c_{34},c_{39},c_{44},c_{49})/d$ lie in

$$\mathcal P=\{q\ge0:\ 2q_4\ge1,\ \ q_4+q_8+q_z\ge1,\ \ q_4+2q_8+q_{14}+q_{28}+q_{34}+q_{39}+2q_{44}+q_{49}\ge1,\ \ \text{and likewise }F_4,F_5\}.$$

All rows have nonnegative coefficients, so every point of $\mathcal P$ is a convex combination of vertices plus a nonnegative vector. $\mathcal P$ has 27 vertices. For each vertex, and if its $z$ is positive for each of the three places 5, 6, 9 where $z$ can sit, one table lists pinned maps with exactly these masses that satisfy (3) on all 105 pairs. This makes **57 tables** with 414 maps. For the given $g$, average the tables with the convex weights, and over the place of $z$ in the proportion $c_5:c_6:c_9$; no mass is overspent. All remaining mass keeps its base maps. Adding the base cost gives a contraction for $g$. $\square$

**Step 2. At least three merged terms, and only eight patterns with three.** Put $X_i=\{I_i,W_i\}$ and $Y_i=\{P_i,T_i\}$. Step 1 says that a facet has a term in $X_D\cup Y_E$. Permuting $C,D,E$, it has one in $X_i\cup Y_j$ for all $i\neq j$. These six conditions are the edges of the hexagon $X_C\,Y_D\,X_E\,Y_C\,X_D\,Y_E$. Each merged term sits at one vertex and meets two edges ($I_0$ meets none). So $m\ge3$, and for $m=3$ the terms occupy alternate vertices: one from each $X_i$, or one from each $Y_i$. Up to $C,D,E$ the possibilities are

$$\{0,11,12\},\ \{9,11,12\},\ \{0,1,12\},\ \{2,5,7\},\ \{2,5,10\},\ \{2,6,10\},\ \{0,1,4\},\ \{3,6,10\}.$$

**Step 3. The first six patterns.** Relabelled copies of $G_1,\dots,G_7$ give necessary bounds.

* $\{0,11,12\}$ and $\{9,11,12\}$: the bound is $0\ge b$, which is impossible.
* $\{0,1,12\}$: $2c_0,\,2c_1,\,c_{12}\ge b$. The inequality $K_C=L_C+\frac12(2T_C-P_C-I_D-I_E)=\sigma+\frac12P_C-W_C-\frac12(I_D+I_E)$ is valid, and $h-bK_C$ has the single positive term $aQ$.
* $\{2,5,7\},\{2,5,10\},\{2,6,10\}$: each of the three merged masses is at least $b/2$. Subtract $\frac b2(2\sigma-P_C-P_D-P_E)$, which is valid by (One input). The remainder has positive terms $aQ$ plus, respectively, nothing, $\frac b2P_E$, or $\frac b2(P_D+P_E)$, with mass at least $\frac b2$ on $T_E$, or on both $T_D$ and $T_E$. It is valid by an explicit map construction for all real masses, given in [evidence/SWEEPS.md](evidence/SWEEPS.md).

In each case a valid inequality without $Q$ term has been split off, so $h$ is not a facet.

**Step 4. The triples $\{0,1,4\}$ and $\{3,6,10\}$.** Here (2) expresses $b$ and the merged masses linearly in the $V$-masses $x\in\mathbb R^{36}_{\ge0}$, subject to five equations: $\lambda_{Ai}=\lambda_{Bi}$ for three $i$, and two more.

* $\{0,1,4\}$: $c_{I_i}=b+\lambda_i$ and $\lambda_{ij}=b+\lambda_i+\lambda_j$.
* $\{3,6,10\}$: all $\lambda_{ij}$ equal one number $s$, $u_i:=c_{T_i}=s-\lambda_i$ and $b=2s-\sum\lambda_i$. Validity requires $3u_i\ge b$ (from $G_2$ relabelled). Two of these cannot be equalities when $b>0$, since then $\lambda_l=u_i+u_j-b=-b/3<0$.

Consider the cone of all $x\ge0$ with these equations, $b\ge0$, and $3u_i\ge b$ in the second case. A generator with $b=0$ gives a valid $h$ by (One input). A generator with $b>0$ is an extreme ray of $\{x\ge0,\text{ five equations}\}$, or, in the second case, of its intersection with one hyperplane $3u_i=b$. Complete enumeration gives 29 and 542 orbits of such rays. For each one an explicit identity writes it as a positive sum of valid inequalities, at least one of them not parallel to it. So all generators are valid. A facet in the cone would be parallel to each generator in its decomposition, hence to one with $b>0$; but none of those is a facet. This proves Theorem 1. $\square$

## 3. Proof of Theorem 2

Let $h$ be a type1112 facet with $k+m\le10$. By Theorem 1, $k\le6$.

**Supports.** Validity and (2) give nine conditions on the $V$-masses: $\lambda_{Ai}=\lambda_{Bi}$ for $i=C,D,E$, and $\lambda_j+\lambda_{ij}-\lambda_i\ge0$ for ordered $i\ne j$ in $\{C,D,E\}$. The latter is the slack of the star graph with weights $2,2,1,3$ to $A,B,i,j$.

*Extension.* The $V$-support $S_0$ of $h$ lies in a set $S\subset V$ with $|S|=6$ that carries some strictly positive masses obeying the nine conditions. To see this, let $J=\{44,45,48,49\}$, the partitions in which none of $C,D,E$ is joined to $A$ or $B$. Adding mass on $J$ preserves the equations and never lowers the six expressions. If at least two elements of $S_0$ lie outside $J$, fill up from $J$. Exactly one outside $J$ is impossible: it would join some $i$ to exactly one of $A,B$. If $S_0\subset J$, take $J\cup\{14,28\}$ with equal masses on $14=B{:}ACDE$ and $28=A{:}BCDE$.

All 1,947,792 six-element subsets of $V$ are tested, up to the 12 permutations preserving $\{A,B\}$. The equations exclude 125,160 orbits and the inequalities 17,780 more. This leaves **22,680** sets $S$.

**Cones.** For each such $S$ let $P_S\subset\mathbb R^{21}_{\ge0}$ be the cone of magnitudes $(a,b,c_\rho)$, $\rho\in U\cup S$, defined by the ten Bell equations and the inequalities $h\cdot s_G\ge0$ for a listed finite set of graphs. The lists draw on 719 relabelled vectors of 273 graphs. They need not be sufficient for validity: they are only necessary conditions, so $h\in P_S$ after a permutation. All extreme rays of $P_S$ with at most ten right-hand terms are computed by double description. Rays with more terms are dropped at every stage. That loses nothing: a new ray has the union of its parents' supports, and the adjacency test for two rays only involves rays supported in that union.

**Rays.** Rays with $a=0$ or $b=0$ are valid by (One input); $a=b=0$ forces $h=0$. The rays with $a,b>0$ form **99,223** orbits. For **98,852** of them an identity $n\,r=\sum w_ig_i$ is supplied, with integers $n,w_i>0$, valid $g_i$ and at least one $g_i$ not parallel to $r$. The $g_i$ are terminal permutations of 22,592 inequalities, each proved by contraction maps. The other **371** are facets, each with the proof demanded in [Def], section 2.

**Conclusion.** $h$ is a positive combination of extreme rays of $P_S$. Their supports lie in that of $h$, so they have at most ten right-hand terms and are all valid. By (Split) $h$ is parallel to each of them, so it is one of the 371. Coefficients were real throughout. $\square$

## 4. Every computation the proof relies on

All arithmetic is exact. Here items 1 to 8 are run by the independent checker in
`scripts/through10/` and item 9 by the integrated facet verifier.

| | computation | data in `evidence/` |
|---|---|---|
| 1 | Vectors of $G_1,\dots,G_7$ from their edges; the five identities for $F_j$; the map for $L_C$ | `graphs.json` |
| 2 | The 27 vertices of $\mathcal P$, from all bases; the 57 tables, all pins, masses and pairs | `tables-57.jsonl` |
| 3 | The eight patterns, and the bounds of step 3 | `graphs.json` |
| 4 | The pointwise inequalities used in `SWEEPS.md`, on all 51 partitions | none |
| 5 | The 29 + 542 ray orbits of step 4, their identities, and the maps of all summands | `triples.json.xz` |
| 6 | The nine conditions on all 1,947,792 sets; the vectors of 273 graphs; the sparse rays of 22,680 cones | `sparse-graphs`, `-rows`, `-sections` `.xz`, repository `cones.cpp` |
| 7 | Contraction, on every pair of records, for the 22,592 inequalities; the 98,852 identities | `sparse-images`, `-atoms`, `-splits` `.xz` |
| 8 | The rays without an identity are exactly the 371 rows of `list-371.csv` | `list-371.csv` |
| 9 | The 371 are facets: maps, 50 tight graphs of rank 50, one graph with positive slack. 159 original and 212 submitted. | [Integrated type1112 records](../README.md) |

**What is trusted.** The Python interpreter, NumPy, the C++ compiler and the hardware. No floating-point arithmetic is used. Integer operations use bounded fixed-width or arbitrary-precision integers. The repository compiles `cones.cpp` with assertions enabled.

The hand arguments are the facts of section 1, steps 1 to 4, `SWEEPS.md`, the extension argument, the statement on dropped rays, and the conclusion.
