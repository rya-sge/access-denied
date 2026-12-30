#include <flat_map>
#include <flat_set>
#include <iostream>
int main() { std::flat_set<int> s{5, 1, 3, 1}; std::flat_map<int, char> m{{2, 'b'}, {1, 'a'}}; for (int x : s) std::cout << x << ' '; std::cout << m.at(1) << '\n'; }
