// Circular buffer with a fixed capacity, compared with std::deque on random operations.
#include <cstddef>
#include <deque>
#include <iostream>
#include <memory>
#include <random>
#include <stdexcept>
template <typename T> class Ring {
    std::unique_ptr<T[]> data_; std::size_t cap_, first_ = 0, size_ = 0;
    std::size_t at(std::size_t logical) const { return (first_ + logical) % cap_; }
public:
    explicit Ring(std::size_t n) : data_(new T[n]), cap_(n) { if (n == 0) throw std::invalid_argument("capacity"); }
    std::size_t size() const { return size_; }
    T& operator[](std::size_t i) { return data_[at(i)]; }
    void push_back(T v) { if (size_ == cap_) throw std::length_error("full"); data_[at(size_)] = std::move(v); ++size_; }
    void push_front(T v) { if (size_ == cap_) throw std::length_error("full"); const auto p = at(cap_ - 1); data_[p] = std::move(v); first_ = p; ++size_; }
    void pop_back() { if (!size_) throw std::out_of_range("empty"); --size_; }
    void pop_front() { if (!size_) throw std::out_of_range("empty"); first_ = at(1); --size_; }
};
int main() { std::mt19937 r(11); Ring<int> a(7); std::deque<int> b; bool ok = true;
    for (int i = 0; i < 200'000; ++i) { const int op = r() % 4;
        if (op < 2 && b.size() < 7) { if (op) { a.push_back(i); b.push_back(i); } else { a.push_front(i); b.push_front(i); } }
        else if (op >= 2 && !b.empty()) { if (op == 2) { a.pop_back(); b.pop_back(); } else { a.pop_front(); b.pop_front(); } }
        ok = ok && a.size() == b.size(); for (std::size_t k = 0; k < b.size(); ++k) ok = ok && a[k] == b[k]; }
    std::cout << "circular buffer against std::deque, 200000 operations: " << (ok ? "identical" : "ERROR") << '\n'; return !ok; }
