// Copies made when an exception is caught by reference and by value.
#include <cstdio>
struct E { E() = default; E(const E&) { std::puts("copy"); } };
int main() {
    try { throw E{}; } catch (const E& e) { std::printf("by reference\n"); }
    try { throw E{}; } catch (E e) { std::printf("by value\n"); }
}
