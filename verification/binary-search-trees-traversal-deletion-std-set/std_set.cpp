// Comparisons made by std::set and std::map operations, and the functions added since C++14.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <iterator>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <vector>
static std::uint64_t cmps; struct Less { bool operator()(int a, int b) const { ++cmps; return a < b; } };
int main() { const int n = 100'000; bool ok = true;
    { std::set<int, Less> s; cmps = 0; for (int i = 0; i < n; ++i) s.insert(i); std::cout << "increasing keys, comparisons per insertion: without hint " << double(cmps) / n; std::set<int, Less> h; cmps = 0; for (int i = 0; i < n; ++i) h.insert(h.end(), i); std::cout << ", hint end() " << double(cmps) / n << '\n'; ok = ok && cmps < 3u * n; }
    { std::vector<int> v(n); for (int i = 0; i < n; ++i) v[i] = i; cmps = 0; std::set<int, Less> s(v.begin(), v.end()); std::cout << "construction from a sorted range: " << double(cmps) / n << " comparisons per element\n"; ok = ok && cmps < 3u * n; }
    { std::vector<int> a{1, 1, 1, 2}, b{1, 1, 3}, u, i, d; std::set_union(a.begin(), a.end(), b.begin(), b.end(), std::back_inserter(u)); std::set_intersection(a.begin(), a.end(), b.begin(), b.end(), std::back_inserter(i)); std::set_difference(a.begin(), a.end(), b.begin(), b.end(), std::back_inserter(d));
      std::cout << "inputs with duplicates {1,1,1,2} and {1,1,3}: union"; for (int x : u) std::cout << ' ' << x; std::cout << "; intersection"; for (int x : i) std::cout << ' ' << x; std::cout << "; difference"; for (int x : d) std::cout << ' ' << x; std::cout << '\n'; ok = ok && u == std::vector<int>{1, 1, 1, 2, 3}; }
    { std::map<std::string, int> m{{"a", 1}}; const bool found = m.contains("z"); const auto before = m.size(); m["z"]; auto [it, added] = m.try_emplace("a", 9); m.insert_or_assign("a", 5);
      std::cout << "contains " << found << ", size " << before << " then " << m.size() << " after m[\"z\"]; try_emplace added " << added << ", value now " << it->second << '\n'; auto node = m.extract("a"); node.key() = "b"; m.insert(std::move(node)); std::cout << "extract renamed the key: " << m.contains("b") << '\n';
      std::map<std::string, int, std::less<>> t{{"key", 1}}; ok = ok && t.find(std::string_view("key")) != t.end(); }
    std::cout << "node of std::set<int>: " << sizeof(std::_Rb_tree_node<int>) << " bytes for a " << sizeof(int) << "-byte value\n"; return !ok; }
