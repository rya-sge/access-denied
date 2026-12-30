// Pre-order alone is ambiguous; with in-order it identifies one binary tree, if the labels are distinct.
#include <iostream>
#include <memory>
#include <set>
#include <string>
struct T { char k; std::unique_ptr<T> l, r; };
static std::unique_ptr<T> build(const std::string& pre, const std::string& in) { if (pre.empty()) return nullptr; const auto p = in.find(pre[0]); auto t = std::make_unique<T>(); t->k = pre[0]; t->l = build(pre.substr(1, p), in.substr(0, p)); t->r = build(pre.substr(1 + p), in.substr(p + 1)); return t; }
static std::string post(const std::unique_ptr<T>& t) { return t ? post(t->l) + post(t->r) + t->k : ""; }
static int shapes(int n) { if (n < 2) return 1; int s = 0; for (int i = 0; i < n; ++i) s += shapes(i) * shapes(n - 1 - i); return s; }
int main() { const auto p = post(build("ABDECFG", "DBEAGFC")); std::cout << "post-order of the rebuilt tree: " << p << "; binary trees sharing the pre-order ABC: " << shapes(3) << '\n'; return p != "DEBGFCA"; }
