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


# ---------- 1. Fano plane ----------
FV = list(range(1, 8))
FE = [frozenset(s) for s in ({1, 2, 3}, {1, 4, 5}, {1, 6, 7}, {2, 4, 6}, {2, 5, 7}, {3, 4, 7}, {3, 5, 6})]
pairs_ok = all(sum(1 for e in FE if {a, b} <= e) == 1 for a, b in combinations(FV, 2))
regular = {v: sum(v in e for e in FE) for v in FV}
linear = all(len(a & b) <= 1 for a, b in combinations(FE, 2))
meet_exactly_one = all(len(a & b) == 1 for a, b in combinations(FE, 2))
print("Fano: every pair in exactly one line:", pairs_ok)
print("Fano: degrees:", set(regular.values()), "linear:", linear, "two lines meet in exactly one point:", meet_exactly_one)
print("Fano: Helly (Gilmore):", helly_gilmore(FV, FE))
tri = [FE[0], FE[1], FE[3]]
print("Fano: triangle", [sorted(e) for e in tri], "common point:", set.intersection(*map(set, tri)))
print("Fano: line graph complete:", all(len(n) == 6 for n in line_graph(FE).values()),
      "chordal:", is_chordal(line_graph(FE)))
print("Fano: Graham reduction empties it:", graham_reduces(FE))
# beta-cycle (2, e1, 1, e2, 4, e3, 2) with e1={1,2,3}, e2={1,4,5}, e3={2,4,6}
e1, e2, e3 = FE[0], FE[1], FE[3]
cyc = [(2, e1, e2), (1, e1, e2), (4, e2, e3)]
ok = (1 in e1 and 1 in e2 and 1 not in e3) and (4 in e2 and 4 in e3 and 4 not in e1) and (2 in e3 and 2 in e1 and 2 not in e2)
print("Fano: (2,e1,1,e2,4,e3,2) is a beta-cycle:", ok)
print("Fano: dual is again 3-uniform, 3-regular, pairs-once:",
      all(len(x) == 3 for x in dual(FV, FE)),
      all(sum(1 for x in dual(FV, FE) if {a, b} <= x) == 1 for a, b in combinations(range(7), 2)))


# ---------- 2. hash-based hypertree ----------
def build(d, hp):
    """Nodes: ('n', layer, tree, height, index). Leaves have height 0, roots height hp."""
    adj = {}

    def add(u):
        adj.setdefault(u, set())

    def edge(u, v):
        add(u); add(v)
        adj[u].add(v); adj[v].add(u)

    trees = {}
    for layer in range(d):
        for t in range(2 ** ((d - 1 - layer) * hp)):
            nodes = set()
            for z in range(hp + 1):
                for i in range(2 ** (hp - z)):
                    u = ('n', layer, t, z, i)
                    add(u)
                    nodes.add(u)
                    if z > 0:
                        edge(u, ('n', layer, t, z - 1, 2 * i))
                        edge(u, ('n', layer, t, z - 1, 2 * i + 1))
            trees[(layer, t)] = nodes
    parent_leaf = {}
    for layer in range(d - 1):
        for t in range(2 ** ((d - 1 - layer) * hp)):
            # FIPS 205 Alg. 12 lines 7-8 / RFC 8391 Alg. 16
            leaf = ('n', layer + 1, t >> hp, 0, t % (2 ** hp))
            edge(('n', layer, t, hp, 0), leaf)
            parent_leaf[(layer, t)] = leaf
    return adj, trees, parent_leaf


def footprint(adj, d, hp, t, leaf):
    """Nodes a verifier computes (path) or reads (auth-path siblings) for bottom leaf (t, leaf)."""
    fp = set()
    layer = 0
    while True:
        i = leaf
        for z in range(hp + 1):
            fp.add(('n', layer, t, z, i))
            if z < hp:
                fp.add(('n', layer, t, z, i ^ 1))
            i //= 2
        if layer == d - 1:
            return fp
        leaf, t = t % (2 ** hp), t >> hp
        layer += 1


for d, hp in ((2, 2), (3, 2), (2, 3), (4, 1), (3, 1)):
    adj, trees, parent_leaf = build(d, hp)
    V = list(adj)
    print(f"\nd={d} h'={hp}: |V|={len(V)} T is a tree: {is_tree(adj)}; "
          f"every non-bottom leaf signs exactly one root: "
          f"{sorted(parent_leaf.values()) == sorted(u for u in V if u[3] == 0 and u[1] > 0)}")
    # construction A
    keys = sorted(trees)
    EA = [frozenset(trees[k] | ({parent_leaf[k]} if k in parent_leaf else set())) for k in keys]
    LA = line_graph(EA)
    tot = {i: set() for i in range(len(keys))}
    idx = {k: i for i, k in enumerate(keys)}
    for k in keys:
        if k in parent_leaf:
            p = idx[(k[0] + 1, k[1] >> hp)]
            tot[idx[k]].add(p); tot[p].add(idx[k])
    print("  A: connected in T:", all(connected_in(adj, e) for e in EA),
          "Helly:", helly_gilmore(V, EA)[0] if len(V) <= 60 else "skip",
          "L(H) chordal:", is_chordal(LA), "L(H) == tree of trees:", LA == tot,
          "dual alpha-acyclic:", graham_reduces(dual(V, EA)))
    # construction B
    EB = [frozenset(footprint(adj, d, hp, t, l))
          for t in range(2 ** ((d - 1) * hp)) for l in range(2 ** hp)]
    root = ('n', d - 1, 0, hp, 0)
    print("  B: connected in T:", all(connected_in(adj, e) for e in EB),
          "all contain PK.root:", all(root in e for e in EB),
          "L(H) chordal:", is_chordal(line_graph(EB)),
          "dual alpha-acyclic:", graham_reduces(dual(V, EB)))
