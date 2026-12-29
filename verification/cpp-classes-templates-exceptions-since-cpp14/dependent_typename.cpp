// No typename needed in an alias declaration (C++20).
#include <vector>
template <typename T> using RIter = std::vector<T>::reverse_iterator;
int main() { std::vector<int> v{1, 2}; RIter<int> i = v.rbegin(); return *i == 2 ? 0 : 1; }
