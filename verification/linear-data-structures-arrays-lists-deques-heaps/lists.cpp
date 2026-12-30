// A doubly linked list with one sentinel node: swap, move, splice, insertion and merge sorts without copying values.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <random>
#include <utility>
#include <vector>
struct Node { Node *next, *prev; int value; };
struct List { Node end{&end, &end, 0};
    List() = default; List(const List&) = delete; List& operator=(const List&) = delete;
    ~List() { for (Node* n = end.next; n != &end;) delete std::exchange(n, n->next); }
    void insert(Node* m, int v) { Node* n = new Node{m, m->prev, v}; m->prev->next = n; m->prev = n; }
    std::vector<int> values() const { std::vector<int> r; for (Node* n = end.next; n != &end; n = n->next) r.push_back(n->value);
        std::vector<int> back; for (Node* n = end.prev; n != &end; n = n->prev) back.push_back(n->value); std::reverse(back.begin(), back.end()); return r == back ? r : std::vector<int>{-1}; } };
static void swap_nodes(Node* a, Node* b) { if (a == b) return; Node *ap = a->prev, *as = a->next, *bp = b->prev, *bs = b->next;
    std::swap(ap->next, bp->next); std::swap(a->next, b->next); std::swap(as->prev, bs->prev); std::swap(a->prev, b->prev); }
static void splice(Node* before, Node* first, Node* last) {   // moves [first, last) in front of "before"
    if (first == last || before == last) return; Node *fp = first->prev, *lp = last->prev, *bp = before->prev;
    fp->next = last; last->prev = fp; bp->next = first; first->prev = bp; lp->next = before; before->prev = lp; }
static std::uint64_t cmps;
static void insertion_sort(List& l) { for (Node* k = l.end.next; k != &l.end;) { Node *t = k->next, *i = k; while (i->prev != &l.end && (++cmps, k->value < i->prev->value)) i = i->prev; if (i != k) splice(i, k, t); k = t; } }
static Node* merge_sort(Node* first, std::size_t n, Node*& last) {   // returns the new first node; last = node after the n sorted ones
    if (n <= 1) { last = n ? first->next : first; return first; }
    Node *mid, *stop; first = merge_sort(first, n / 2, mid); Node* before = first->prev; mid = merge_sort(mid, n - n / 2, stop); 
    Node* a = before->next; Node* b = mid; while (a != b && b != stop) { ++cmps; if (b->value < a->value) { Node* c = b->next; splice(a, b, c); b = c; } else a = a->next; }
    last = stop; return before->next; }
int main() { bool ok = true; std::mt19937 r(2);
    for (int i = 0; i < 6; ++i) for (int j = 0; j < 6; ++j) { List l; std::vector<int> e; std::vector<Node*> n; for (int k = 0; k < 6; ++k) { l.insert(&l.end, k); n.push_back(l.end.prev); e.push_back(k); } swap_nodes(n[i], n[j]); std::swap(e[i], e[j]); ok = ok && l.values() == e; }
    std::cout << "swap of two nodes, 36 pairs, neighbours included: " << (ok ? "correct" : "ERROR") << '\n';
    for (int size : {0, 1, 2, 3, 10, 1000}) { List a, b; std::vector<int> e; for (int k = 0; k < size; ++k) { const int x = r() % 100; a.insert(&a.end, x); b.insert(&b.end, x); e.push_back(x); }
        std::sort(e.begin(), e.end()); cmps = 0; insertion_sort(a); const auto ci = cmps; cmps = 0; Node* last; merge_sort(b.end.next, size, last); ok = ok && a.values() == e && b.values() == e;
        if (size == 1000) std::cout << "1000 nodes: insertion sort " << ci << " comparisons, merge sort " << cmps << '\n'; }
    std::cout << (ok ? "list sorts correct in both directions" : "ERROR") << '\n'; return !ok; }
