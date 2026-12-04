# Verification: hypergraphs, hypertrees and the XMSS hypertree

Brute-force checks for the article `_posts/2025-11-25-hypergraph-hypertree.md`.

- `check_hyper.py`: Python 3 standard library only (`itertools`), no input files, no network.
- `check_hyper_output.txt`: its output.
- `check_extra.py`: the small worked examples (the dual of {1,2,3}, {3,4}, {4,5} and its
  unique host tree, the 4-cycle that is Helly but has a non-chordal line graph, an
  α-acyclic hypergraph that is not β-acyclic). Standard library only.
- `check_extra_output.txt`: its output.
  The line `X: every vertex-induced subhypergraph (edges inside V') alpha-acyclic: True` tests a
  different notion: the hyperedges contained in a vertex subset V'. Bretto's Theorem 4.13
  (β-acyclic if and only if every subhypergraph is α-acyclic) uses subhypergraphs in the sense of
  p. 2, any subfamily of hyperedges. The line just above it, the subfamily {1,2,4}, {2,3,5},
  {1,3,6} that is not α-acyclic, is the check that matches the theorem, and agrees with the
  β-cycle found in X.

Run from this directory:

```bash
python3 -I check_hyper.py
python3 -I check_extra.py
```

What it checks:

1. **Fano plane** (the article's labelling): every pair of points lies on exactly one line, the
   hypergraph is 3-regular and linear, its line graph is complete (so chordal), and a
   β-cycle exists. Two results are expected to be `False`: the Gilmore triple test fails
   on the triangle {1,2,3}, {1,4,5}, {2,4,6} (not Helly, hence not a hypertree), and the
   Graham reduction cannot start (not α-acyclic).
2. **Hash-based hypertree** of d layers of XMSS trees of height h', for five cases:
   (d, h') = (2, 2), (3, 2), (2, 3), (4, 1), (3, 1). The Gilmore triple test for reading A
   is skipped (printed `skip`) in the two largest cases, (3, 2) and (2, 3), because it is
   cubic in the number of hyperedges; there Helly follows from the hypertree property. In every case, the graph T made of the Merkle trees plus one edge from each lower root to
   the leaf that signs it is a tree. For both hyperedge choices of the article
   (A: one XMSS tree plus its signing leaf; B: the footprint of one signature), every
   hyperedge is connected in T, the hypergraph is Helly (where tested), its line graph is chordal and
   its dual is α-acyclic. For A, the line graph equals the "tree of XMSS trees" of
   FIPS 205 §3 and §7 (RFC 8391 §4.2 calls the same structure "a so-called hypertree").

The hypergraph reading of the signature structure is the article's own construction,
not something RFC 8391 or FIPS 205 define. The checks cover small instances only; the
article gives the general proof.
