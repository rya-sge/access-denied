// Insertion while iterating, erasure in one call, list iterators after splice, sizes.
#include <array>
#include <deque>
#include <forward_list>
#include <iostream>
#include <iterator>
#include <list>
#include <vector>
int main() {
    std::vector<int> v{2, 3, 4}; for (auto i = v.begin(); i != v.end(); ++i) if (*i % 2 == 0) { i = v.insert(i, 42); ++i; }
    for (int x : v) std::cout << x << ' '; std::cout << "(insert with the returned iterator)\n"; bool ok = v == std::vector<int>{42, 2, 3, 42, 4};
    std::list<int> l{1, 2, 3, 4, 5, 6}; auto i4 = std::next(l.begin(), 3); l.splice(l.begin(), l, i4); std::cout << "after splice, position " << std::distance(l.begin(), i4) << ", value " << *i4 << '\n';
    std::vector<int> a{1, 2, 1}; std::list<int> b{1, 2, 1}; std::forward_list<int> c{1, 2, 1};
    std::cout << "std::erase removed " << std::erase(a, 1) << ", " << std::erase(b, 1) << ", " << std::erase(c, 1) << '\n';
    std::cout << "sizeof: vector " << sizeof(std::vector<int>) << ", list " << sizeof(std::list<int>) << ", forward_list " << sizeof(std::forward_list<int>) << ", deque " << sizeof(std::deque<int>) << ", array<int,100> " << sizeof(std::array<int, 100>) << '\n';
    return !(ok && *i4 == 4 && a.size() == 1);
}
