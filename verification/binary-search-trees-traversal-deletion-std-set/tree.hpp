// Unbalanced binary search tree used by the tests: insertion, Hibbard deletion, rank, selection, rebalancing.
#pragma once
#include <algorithm>
#include <cstddef>
#include <vector>
struct Node { int key; Node *left = nullptr, *right = nullptr; std::size_t size = 1; };
inline std::size_t size(const Node* r) { return r ? r->size : 0; }
inline void update(Node* r) { r->size = 1 + size(r->left) + size(r->right); }
inline void insert(Node*& r, int k) { if (!r) { r = new Node{k}; return; } if (k < r->key) insert(r->left, k); else if (r->key < k) insert(r->right, k); update(r); }
inline Node* take_min(Node*& r) { if (r->left) { Node* m = take_min(r->left); update(r); return m; } Node* m = r; r = r->right; return m; }
inline Node* take_max(Node*& r) { if (r->right) { Node* m = take_max(r->right); update(r); return m; } Node* m = r; r = r->left; return m; }
inline void erase(Node*& r, int k, bool use_max = false) {
    if (!r) return;
    if (k < r->key) erase(r->left, k, use_max); else if (r->key < k) erase(r->right, k, use_max);
    else { Node* old = r;
        if (!r->left) r = r->right; else if (!r->right) r = r->left;
        else if (use_max) { Node* m = take_max(old->left); m->left = old->left; m->right = old->right; r = m; }
        else { Node* m = take_min(old->right); m->right = old->right; m->left = old->left; r = m; }   // detach first, then link
        delete old; }
    if (r) update(r); }
inline std::size_t rank(const Node* r, int k) { if (!r) return 0; if (k < r->key) return rank(r->left, k); if (r->key < k) return size(r->left) + 1 + rank(r->right, k); return size(r->left); }
inline const Node* select(const Node* r, std::size_t n) { const std::size_t t = size(r->left); return n == t ? r : n < t ? select(r->left, n) : select(r->right, n - t - 1); }
inline int height(const Node* r) { return r ? 1 + std::max(height(r->left), height(r->right)) : 0; }
inline std::size_t total_level(const Node* r, std::size_t p) { return r ? p + total_level(r->left, p + 1) + total_level(r->right, p + 1) : 0; }
inline void in_order(const Node* r, std::vector<int>& out) { if (r) { in_order(r->left, out); out.push_back(r->key); in_order(r->right, out); } }
inline void flatten(Node* r, Node*& list, std::size_t& n) { if (!r) return; flatten(r->right, list, n); Node* left = r->left; r->right = list; r->left = nullptr; list = r; ++n; flatten(left, list, n); }
inline Node* build(Node*& list, std::size_t n) { if (!n) return nullptr; Node* left = build(list, (n - 1) / 2); Node* r = list; list = list->right; r->left = left; r->right = build(list, n / 2); update(r); return r; }
inline void destroy(Node* r) { if (r) { destroy(r->left); destroy(r->right); delete r; } }
