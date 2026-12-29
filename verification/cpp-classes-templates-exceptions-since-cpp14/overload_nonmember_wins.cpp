// Member and non-member operators compete in one overload set: here the non-member is the better match.
#include <cstdio>
struct A { void operator+(long) const { std::puts("member(long)"); } };
void operator+(const A&, int) { std::puts("non-member(int)"); }
int main() { A a; a + 1; }
