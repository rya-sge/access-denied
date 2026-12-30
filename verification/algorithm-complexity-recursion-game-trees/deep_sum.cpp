// A recursion of depth n. Without tail-call elimination it exhausts the stack.
#include <cstdint>
#include <cstdlib>
#include <iostream>
#if defined(MUST)
#  if defined(__clang__)
#    define TAIL [[clang::musttail]]
#  else
#    define TAIL [[gnu::musttail]]
#  endif
#else
#  define TAIL
#endif
static std::uint64_t sum(std::uint64_t n, std::uint64_t acc) {
    if (n == 0) return acc;
    TAIL return sum(n - 1, acc + n);
}
int main(int argc, char** argv) {
    const std::uint64_t n = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 1000;
    std::cout << "sum(" << n << ")=" << sum(n, 0) << '\n';
}
