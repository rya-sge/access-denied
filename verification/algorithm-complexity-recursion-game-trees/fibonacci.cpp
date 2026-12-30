// Call counts of the naive recursion against A(n) = 2F(n+1) - 2, with F(0)=0 and F(1)=1.
#include <cstdint>
#include <iostream>
#include <vector>
using u64 = std::uint64_t;
static u64 calls = 0;
static u64 naive(unsigned n) { ++calls; return n < 2 ? n : naive(n - 1) + naive(n - 2); }
static u64 iterative(unsigned n) { u64 a = 0, b = 1; while (n--) { const u64 t = a + b; a = b; b = t; } return a; }
static u64 memo(unsigned n, std::vector<u64>& seen) {
    ++calls;
    if (n < 2) return n;
    if (seen[n]) return seen[n];
    const u64 below = memo(n - 1, seen);
    return seen[n] = below + memo(n - 2, seen);
}
int main() {
    bool ok = true;
    for (unsigned n = 0; n <= 32; ++n) {
        calls = 0; const u64 f = naive(n); const u64 further = calls - 1;   // calls made by the first one
        ok = ok && f == iterative(n) && further == 2 * iterative(n + 1) - 2;
        if (n == 5 || n == 30) std::cout << "naive n=" << n << " value=" << f << " recursive calls=" << further << '\n';
    }
    for (unsigned n : {30u, 90u}) { std::vector<u64> seen(n + 1); calls = 0; const u64 f = memo(n, seen);
        ok = ok && f == iterative(n); std::cout << "memo n=" << n << " value=" << f << " recursive calls=" << calls - 1 << '\n'; }
    std::cout << "F(93)=" << iterative(93) << " is the last value that fits in 64 bits; F(94) wraps to " << iterative(94) << '\n';
    std::cout << (ok ? "formula 2F(n+1)-2 holds for n=0..32" : "ERROR") << '\n';
    return !ok;
}
