# The remainders in step 3 of PROOF.md are valid

Notation as in PROOF.md: $P_D=ABD{:}CE$, $P_E=ABE{:}CD$, $T_D=ABD{:}C{:}E$, $T_E=ABE{:}C{:}D$. This is a hand proof. Its pointwise inequalities are checked on all 51 partitions by `scripts/through10/structural.py`.

**Lemma.** Let $R=aQ+d_DP_D+d_EP_E-\sum_\rho p_\rho\,\rho$ with $a>0$, $d_D,d_E\ge0$, $p_\rho\ge0$ and $DR=0$. If $d_i>0$ assume that $P_i$ does not occur on the right and that $p_{T_i}\ge d_i$. Then $R$ is valid.

In step 3 the lemma is used with $(d_D,d_E)=(0,\frac b2)$ for $\{2,5,10\}$ and $(\frac b2,\frac b2)$ for $\{2,6,10\}$.

## Construction

A record is $(x,H,K)$ with $x$ a terminal, $H$ a block of $P_D$ and $K$ a block of $P_E$. If one $d_i$ is zero, omit that input and its sweep. Regard the mass of each right-hand $\rho$ as an interval of length $p_\rho$. Every piece of mass carries its own map. All maps start at the base colour $\rho(x)$.

Let $i\in\{D,E\}$ and let $H$ be a block of $P_i$ not containing $x$. A piece of $\rho$ is *eligible* for $(x,H)$ if $\rho$ puts all of $H$ in one block and $x$ in another. **Sweep $i$**: at every record that asks for a block $H\not\ni x$ of $P_i$, take the first $d_i$ units of eligible mass, in an order that depends only on $H$, and change their colour from $\rho(x)$ to $\rho(H)$. No $\rho$ on the right puts both blocks of $P_i$ in single blocks, since that $\rho$ would be $P_i$. So a piece is eligible for at most one of the two blocks of $P_i$, and the two orders may be chosen independently.

**There is enough eligible mass.** Take $i=D$; $i=E$ follows by exchanging $D$ and $E$.

* $x=C$ or $E$, $H=ABD$: the mass on $T_D$ is eligible and is at least $d_D$. Put $T_D$ first in the order for $ABD$, so only $T_D$ is used.
* $x=A$ or $B$, $H=CE$: pointwise $D_{xC}-D_{CE}\le[\,C\sim E\not\sim x\,]$, and by $DR=0$ the left side has total mass $(a+d_D+d_E)-(a+d_E)=d_D$.
* $x=D$, $H=CE$: the same with $D_{DE}-D_{CE}\le[\,C\sim E\not\sim D\,]$, total $(a+d_D+d_E)-(a+d_E)=d_D$.

**No piece is changed twice at one record.** For $x=C$ the sweeps use only $T_D$ and only $T_E$. For $x=D$ with $H=CE$ and $K=ABE$, sweep $E$ uses only $T_E$, which does not join $C$ and $E$. For $x=E$ exchange the roles. There remain $x=A,B$ with $H=CE$ and $K=CD$. Pointwise

$$D_{xC}-D_{CD}-D_{CE}+D_{DE}\le[\,x\not\sim C\ \text{and}\ (C\sim D\ \text{or}\ C\sim E)\,],$$

and the left side has total mass $(a+d_D+d_E)-(a+d_D)-(a+d_E)+(a+d_D+d_E)=d_D+d_E$. So the union of the two eligible sets has mass at least $d_D+d_E$. In both orders put the $\rho$ that do not join all of $C,D,E$ first, and run through the $\rho$ that join $C,D,E$ in opposite directions, also inside each interval. The two eligible sets intersect only in the second part, where each record meets the same eligible pieces in opposite order. The two amounts used there add up to at most the mass available, by the union bound and the two single bounds. So they do not overlap.

**Pins.** At the record of terminal $x$ both requested blocks contain $x$, so nothing is changed.

## One sweep

For sweep $i$ alone, the total cost between records $(x,H)$ and $(y,K)$ changes by at most

$$d_i\big([H\ne K]-[P_i(x)\neq P_i(y)]\big).\tag{*}$$

* *$x=y$, $H\ne K$.* Exactly one of the two blocks does not contain $x$. That record moves $d_i$ units, each creating one disagreement. The change is $d_i$.
* *$H=K$, both $x,y\in H$.* Nothing changes.
* *$H=K$, $x\notin H\ni y$.* Before the change the $d_i$ moved units disagree with $\rho(y)=\rho(H)$, afterwards they agree. The change is $-d_i$.
* *$H=K$, both outside $H$.* Now $P_i(x)=P_i(y)$, so the change must be shown to be at most 0. Let $x$ be the row that stops first. Up to that point every piece with $H$ in one block has colour $\rho(H)$ at both records afterwards, and no other piece moves, so no cost rises. If $y$ has moved $e$ units by then, at least $d_i-e$ units were moved by $x$ alone; each of these removes a disagreement. After that point $y$ moves $d_i-e$ further units, each adding at most one disagreement. The sum is at most 0.
* *General pair.* Go through the record $(x,K)$. The cost obeys the triangle inequality and the base costs add up along this path.

## Two sweeps

Fix a piece of $\rho$ and two records. Let $\beta$ be the disagreement of the base colours, $\delta_D$ and $\delta_E$ the disagreement with one sweep, and $\delta$ with both. Then $\delta-\beta\le(\delta_D-\beta)+(\delta_E-\beta)$. This is an equality if at most one sweep acts on the piece at these two records. Otherwise, as no piece is changed twice at one record, sweep $D$ changes one record to $\rho(H)$ and sweep $E$ the other to $\rho(K)$. A block of $P_D$ and a block of $P_E$ always share a terminal, so these colours are equal and $\delta=0$. Each single sweep alone creates a disagreement, because the unchanged record was eligible, so $\delta_D=\delta_E=1$. The claim reads $-\beta\le2-2\beta$, which holds.

Sum over all pieces, use (*) for both sweeps, and add the base cost, which by $DR=0$ equals $a[x\ne y]+d_D[P_D(x)\ne P_D(y)]+d_E[P_E(x)\neq P_E(y)]$. The total cost between $(x,H,K)$ and $(y,H',K')$ is at most $a[x\neq y]+d_D[H\ne H']+d_E[K\neq K']$. Cutting the intervals at their finitely many break points gives finitely many pinned maps with positive real weights. $\square$
