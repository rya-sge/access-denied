// std::vector moves on reallocation only if the move cannot throw (or the type cannot be copied).
#include <cstdio>
#include <vector>
struct MayThrow { MayThrow() = default; MayThrow(const MayThrow&) { std::puts("MayThrow copied"); } MayThrow(MayThrow&&) { std::puts("MayThrow moved"); } };
struct NoThrow { NoThrow() = default; NoThrow(const NoThrow&) { std::puts("NoThrow copied"); } NoThrow(NoThrow&&) noexcept { std::puts("NoThrow moved"); } };
int main() { std::vector<MayThrow> a(1); a.reserve(a.capacity() + 1); std::vector<NoThrow> b(1); b.reserve(b.capacity() + 1); }
