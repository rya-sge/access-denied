// Counting sort and an LSD radix sort: no comparison between elements.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>
static void counting(std::vector<unsigned char>& v) { std::array<std::size_t, 256> n{}; for (auto x : v) ++n[x]; auto out = v.begin();
    for (int k = 0; k < 256; ++k) out = std::fill_n(out, n[k], static_cast<unsigned char>(k)); }
static void radix(std::vector<std::uint32_t>& v) { std::vector<std::uint32_t> t(v.size());
    for (int s = 0; s < 32; s += 8) { std::array<std::size_t, 257> pos{}; for (auto x : v) ++pos[((x >> s) & 255) + 1];
        for (int k = 0; k < 256; ++k) pos[k+1] += pos[k]; for (auto x : v) t[pos[(x >> s) & 255]++] = x; v.swap(t); } }
int main() { std::mt19937 r(3); std::vector<unsigned char> a(100'000); std::vector<std::uint32_t> b(100'000);
    for (auto& x : a) x = r() & 255; for (auto& x : b) x = r(); auto c = a; auto d = b; counting(a); radix(b); std::sort(c.begin(), c.end()); std::sort(d.begin(), d.end());
    std::cout << "counting sort " << (a == c) << ", radix sort " << (b == d) << " (1 = same result as std::sort)\n"; return !(a == c && b == d); }
