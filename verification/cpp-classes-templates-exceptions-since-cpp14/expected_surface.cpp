// The surface() example of the exceptions chapter with std::expected (C++23).
#include <cstdio>
#include <expected>
#include <limits>
enum class SurfaceError { not_positive, too_large };
[[nodiscard]] std::expected<int, SurfaceError> surface(int length, int width) {
    if (length <= 0 || width <= 0) return std::unexpected(SurfaceError::not_positive);
    const long long s = static_cast<long long>(length) * width;
    if (s > std::numeric_limits<int>::max()) return std::unexpected(SurfaceError::too_large);
    return static_cast<int>(s);
}
int main() {
    if (auto s = surface(3, 4)) std::printf("%d\n", *s);
    if (auto s = surface(-1, 4); !s) std::printf("error %d\n", static_cast<int>(s.error()));
    if (auto s = surface(100000, 100000); !s) std::printf("error %d\n", static_cast<int>(s.error()));
}
