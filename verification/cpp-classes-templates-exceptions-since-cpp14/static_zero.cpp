// A static data member defined without an initialiser is zero-initialised.
#include <cstdio>
struct V { static int n; inline static int m = 2; };   // inline: C++17
int V::n;
int main() { std::printf("n=%d m=%d\n", V::n, V::m); }
