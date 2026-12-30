// Capacity is reserved, so nothing is reallocated. Debug mode still rejects the old iterator after insert().
#include <iostream>
#include <vector>
int main() { std::vector<int> v{1, 2, 3}; v.reserve(100); auto i = v.begin() + 1; v.insert(i, 42); std::cout << "capacity unchanged: " << (v.capacity() == 100) << std::endl; std::cout << *i << '\n'; }
