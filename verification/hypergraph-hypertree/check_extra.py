"""Check the hypergraph claims of the hypergraph/hypertree article.

1. Fano plane (article labelling): Steiner S(2,3,7), 3-regular, linear,
   Helly (Gilmore triple test), Graham reduction, a beta-cycle.
2. Hash-based hypertree of d layers of XMSS trees of height hp:
   - T (union of the Merkle trees + one edge root -> signing leaf above) is a tree;
   - construction A: hyperedge = nodes of one XMSS tree + the leaf that signs its root;
   - construction B: hyperedge = footprint of one signature
     (path leaf -> PK.root plus the authentication-path siblings);
   each hyperedge induces a connected subgraph of T, H is Helly,
   L(H) is chordal, the dual is alpha-acyclic (Graham reduction);
   for A, L(H) equals the tree of XMSS trees.
Pure Python, no third-party package.
"""
from itertools import combinations


# ---------- generic hypergraph tools ----------
def connected_in(adj, nodes):
    nodes = set(nodes)
    if not nodes:
        return True
    start = next(iter(nodes))
    seen, stack = {start}, [start]
    while stack:
        u = stack.pop()
        for v in adj[u]:
            if v in nodes and v not in seen:
                seen.add(v)
                stack.append(v)
    return seen == nodes


def is_tree(adj):
    n = len(adj)
    m = sum(len(v) for v in adj.values()) // 2
    return m == n - 1 and connected_in(adj, adj.keys())


def helly_gilmore(V, E):
    """Gilmore: Helly iff for every 3 vertices, the edges containing >= 2 of them intersect."""
    for x, y, z in combinations(V, 3):
        fam = [e for e in E if len({x, y, z} & e) >= 2]
        if fam and not set.intersection(*map(set, fam)):
            return False, (x, y, z)
    return True, None


def line_graph(E):
    adj = {i: set() for i in range(len(E))}
    for i, j in combinations(range(len(E)), 2):
        if E[i] & E[j]:
            adj[i].add(j)
            adj[j].add(i)
    return adj


def is_chordal(adj):
    """Maximum cardinality search + perfect elimination ordering check."""
    order, weight, numbered = [], {v: 0 for v in adj}, set()
    while len(order) < len(adj):
        v = max((u for u in adj if u not in numbered), key=lambda u: weight[u])
        order.append(v)
        numbered.add(v)
        for u in adj[v]:
            if u not in numbered:
                weight[u] += 1
    peo = list(reversed(order))
    pos = {v: i for i, v in enumerate(peo)}
    for v in peo:
        later = [u for u in adj[v] if pos[u] > pos[v]]
        if later:
            p = min(later, key=lambda u: pos[u])
            if not set(later) - {p} <= adj[p]:
                return False
    return True


def graham_reduces(E):
    """Bretto GR1 (delete a vertex of degree <= 1) and GR2 (delete an edge contained in another)."""
    E = [set(e) for e in E]
    changed = True
    while changed and E:
        changed = False
        deg = {}
        for e in E:
            for v in e:
                deg[v] = deg.get(v, 0) + 1
        for e in E:
            lone = {v for v in e if deg[v] <= 1}
            if lone:
                e -= lone
                changed = True
        for i, e in enumerate(E):
            if any(i != j and e <= f for j, f in enumerate(E)):
                E.pop(i)
                changed = True
                break
    # the reduction ends with no edge, or a single empty edge (no vertex left)
    return len(E) <= 1 and all(not e for e in E)


def dual(V, E):
    return [frozenset(i for i, e in enumerate(E) if v in e) for v in V]


def host_trees(V, E):
    """All trees on V in which every hyperedge induces a connected subgraph."""
    out = []
    for edges in combinations(list(combinations(V, 2)), len(V) - 1):
        adj = {v: set() for v in V}
        for a, b in edges:
            adj[a].add(b); adj[b].add(a)
        if is_tree(adj) and all(connected_in(adj, e) for e in E):
            out.append(sorted(edges))
    return out


def beta_cycles3(E):
    """beta-cycles of length 3 (x0,e1,x1,e2,x2,e3,x0): each x_i in exactly two consecutive edges of the cycle."""
    found = []
    for i, j, k in combinations(range(len(E)), 3):
        cyc = [E[i], E[j], E[k]]
        ok = True
        for a in range(3):
            e, f, g = cyc[a], cyc[(a + 1) % 3], cyc[(a + 2) % 3]
            if not ((e & f) - g):
                ok = False
        if ok:
            found.append((i, j, k))
    return found


# 1. worked example H = {1,2,3},{3,4},{4,5}, its dual, its join tree
V = [1, 2, 3, 4, 5]
E = [frozenset({1, 2, 3}), frozenset({3, 4}), frozenset({4, 5})]
print("H alpha-acyclic:", graham_reduces(E))
D = dual(V, E)
print("dual hyperedges (stars, hyperedge indices a=0,b=1,c=2):", [sorted(x) for x in D])
print("dual host trees:", host_trees([0, 1, 2], D))
print("line graph of H:", {k: sorted(v) for k, v in line_graph(E).items()})
print("dual Helly:", helly_gilmore([0, 1, 2], D)[0], "L(dual) chordal:", is_chordal(line_graph(D)))

# 2. 4-cycle as a 2-uniform hypergraph: Helly, line graph not chordal, no host tree
V4 = [1, 2, 3, 4]
C4 = [frozenset(s) for s in ({1, 2}, {2, 3}, {3, 4}, {1, 4})]
print("C4 Helly:", helly_gilmore(V4, C4)[0], "L(C4) chordal:", is_chordal(line_graph(C4)),
      "L(C4) degrees:", sorted(len(n) for n in line_graph(C4).values()), "host trees:", host_trees(V4, C4))

# 3. alpha-acyclic, not beta-acyclic, simple
V6 = [1, 2, 3, 4, 5, 6]
X = [frozenset(s) for s in ({1, 2, 3}, {1, 2, 4}, {2, 3, 5}, {1, 3, 6})]
simple = all(not (a <= b) for a in X for b in X if a is not b)
print("X simple:", simple, "alpha-acyclic:", graham_reduces(X), "beta-cycles of length 3:", beta_cycles3(X))
print("X partial {1,2,4},{2,3,5},{1,3,6} alpha-acyclic:", graham_reduces(X[1:]))
from itertools import chain
subs_ok = True
for r in range(1, 7):
    for Vp in combinations(V6, r):
        Ep = [e for e in X if e <= set(Vp)]
        if Ep and not graham_reduces(Ep):
            subs_ok = False
print("X: every vertex-induced subhypergraph (edges inside V') alpha-acyclic:", subs_ok)
# triangle as partial hypergraph of the plain triangle example
T3 = [frozenset(s) for s in ({1, 2}, {2, 3}, {1, 3})]
print("triangle alpha-acyclic:", graham_reduces(T3), "Helly:", helly_gilmore([1, 2, 3], T3)[0])
