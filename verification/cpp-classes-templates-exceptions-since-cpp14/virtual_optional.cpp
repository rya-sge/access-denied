// A virtual function need not be overridden unless it is pure.
#include <cstdio>
struct B { virtual ~B() = default; virtual void f() const { std::puts("B::f"); } };
struct D : B {};
int main() { D d; const B& b = d; b.f(); }
