// Towers of Hanoi: recursive moves compared with a loop that needs no stack.
#include <bit>
#include <iostream>
#include <utility>
#include <vector>
using Moves = std::vector<std::pair<int, int>>;
static void rec(int n, int from, int to, int via, Moves& m) {
    if (n == 0) return;
    rec(n - 1, from, via, to, m); m.emplace_back(from, to); rec(n - 1, via, to, from, m);
}
int main() {
    bool ok = true;
    for (int n = 1; n <= 16; ++n) {
        Moves a, b; rec(n, 0, 2, 1, a);
        for (unsigned k = 1; k < (1u << n); ++k) b.emplace_back((k & (k - 1)) % 3, ((k | (k - 1)) + 1) % 3);
        const int target = n % 2 ? 2 : 1;             // the loop ends on peg 2 for odd n, on peg 1 for even n
        if (target == 1) for (auto& [f, t] : b) { if (f) f = 3 - f; if (t) t = 3 - t; }
        ok = ok && a == b && a.size() == (1u << n) - 1;
    }
    std::cout << (ok ? "recursion and loop give the same 2^n - 1 moves, n=1..16" : "ERROR") << '\n';
    return !ok;
}
