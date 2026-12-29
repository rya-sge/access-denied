// The slide's std::list example, with the constrained algorithm (C++20).
#include <algorithm>
#include <list>
int main() { std::list<int> li{0, 4, 2}; std::ranges::sort(li); }
