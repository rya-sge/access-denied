// Declaring a destructor suppresses the implicit move constructor; the copy is used instead.
#include <cstdio>
#include <utility>
struct M { M() = default; M(const M&) { std::puts("copied"); } M(M&&) noexcept { std::puts("moved"); } };
struct Plain { M m; };
struct WithDtor { M m; ~WithDtor() {} };
int main() { Plain a; Plain b = std::move(a); WithDtor c; WithDtor d = std::move(c); }
