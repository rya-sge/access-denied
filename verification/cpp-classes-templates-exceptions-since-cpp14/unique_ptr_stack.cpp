// The Pile<T, N> exercise with std::optional and a move-based pop (C++17).
#include <array>
#include <cstdio>
#include <optional>
#include <stdexcept>
#include <type_traits>
#include <utility>
template <typename T, std::size_t N> class Stack {
    static_assert(std::is_nothrow_move_constructible_v<T>, "pop() needs a move that cannot throw");
    std::array<T, N> data_{};
    std::size_t size_ = 0;
public:
    [[nodiscard]] bool empty() const noexcept { return size_ == 0; }
    [[nodiscard]] bool full() const noexcept { return size_ == N; }
    void push(const T& value) {
        if (full()) throw std::length_error("push on a full stack");
        data_[size_] = value;   // may throw: size_ is still unchanged
        ++size_;
    }
    [[nodiscard]] std::optional<T> pop() noexcept {
        if (empty()) return std::nullopt;
        return std::move(data_[--size_]);
    }
};
int main() { Stack<int, 2> s; s.push(1); s.push(2); try { s.push(3); } catch (const std::length_error& e) { std::puts(e.what()); }
  while (auto v = s.pop()) std::printf("%d\n", *v); }
