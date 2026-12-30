// Operation counts of the loop shapes used as complexity examples.
#include <cstdint>
#include <iostream>
int main() {
    for (std::uint64_t n : {1024u, 2048u}) {
        std::uint64_t square = 0, triangle = 0, logn = 0, geometric = 0, nlogn = 0;
        for (std::uint64_t i = 0; i < n; ++i) for (std::uint64_t j = 0; j < n; ++j) ++square;
        for (std::uint64_t i = 0; i < n; ++i) for (std::uint64_t j = 0; j < i; ++j) ++triangle;
        for (std::uint64_t i = 1; i < n; i *= 2) ++logn;
        for (std::uint64_t i = 1; i < n; i *= 2) for (std::uint64_t j = 0; j < i; ++j) ++geometric;
        for (std::uint64_t i = 1; i < n; i *= 2) for (std::uint64_t j = 0; j < n; ++j) ++nlogn;
        std::cout << "n=" << n << " square=" << square << " triangle=" << triangle << " doubling=" << logn
                  << " doubling_outer_inner_to_i=" << geometric << " doubling_outer_inner_to_n=" << nlogn << '\n';
    }
}
