// Traversals of a general tree (first child, next sibling, parent) and iteration in pre- and post-order.
#include <iostream>
#include <map>
#include <queue>
#include <string>
struct N { char label; N *parent = nullptr, *child = nullptr, *sibling = nullptr; };
static void pre(N* r, std::string& s) { if (!r) return; s += r->label; for (N* c = r->child; c; c = c->sibling) pre(c, s); }
static void post(N* r, std::string& s) { if (!r) return; for (N* c = r->child; c; c = c->sibling) post(c, s); s += r->label; }
static std::string breadth(N* r) { std::string s; std::queue<N*> q; if (r) q.push(r); while (!q.empty()) { N* n = q.front(); q.pop(); s += n->label; for (N* c = n->child; c; c = c->sibling) q.push(c); } return s; }
static N* next_pre(N* r) { if (r->child) return r->child; while (!r->sibling && r->parent) r = r->parent; return r->sibling; }
static N* next_pre_wrong(N* r) { if (r->child) return r->child; while (r->sibling && r->parent) r = r->parent; return r->sibling; }   // inverted test
static N* first_post(N* r) { while (r && r->child) r = r->child; return r; }
static N* next_post(N* r) { return r->sibling ? first_post(r->sibling) : r->parent; }
static std::string nested(N* r) { std::string s(1, r->label); if (r->child) { s += '('; for (N* c = r->child; c; c = c->sibling) { s += nested(c); if (c->sibling) s += ','; } s += ')'; } return s; }
int main() { std::map<char, N> t; for (char c = 'A'; c <= 'M'; ++c) t[c].label = c;
    const auto add = [&](char p, const std::string& kids) { N** at = &t[p].child; for (char k : kids) { *at = &t[k]; t[k].parent = &t[p]; at = &t[k].sibling; } }; add('A', "BCDE"); add('B', "FG"); add('D', "H"); add('E', "IJK"); add('G', "LM"); N* r = &t['A'];
    std::string a, b, c, d, e; pre(r, a); post(r, b); for (N* n = r; n; n = next_pre(n)) c += n->label; for (N* n = first_post(r); n; n = next_post(n)) d += n->label; for (N* n = r; n && e.size() < 20; n = next_pre_wrong(n)) e += n->label;
    std::cout << "pre-order " << a << ", iterated " << c << "\npost-order " << b << ", iterated " << d << "\nbreadth-first " << breadth(r) << "\nnested " << nested(r) << "\ninverted loop test gives " << e << '\n'; return !(a == "ABFGLMCDHEIJK" && a == c && b == "FLMGBCHDIJKEA" && b == d && breadth(r) == "ABCDEFGHIJKLM"); }
