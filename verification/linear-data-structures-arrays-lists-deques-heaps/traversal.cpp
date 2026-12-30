// Time to sum a vector, a deque and a list whose nodes are scattered in memory. Orders of magnitude only.
#include <algorithm>
#include <chrono>
#include <deque>
#include <iostream>
#include <list>
#include <numeric>
#include <random>
#include <vector>
template <class C> static double ns(const C& c) { double best = 1e9; for (int k = 0; k < 5; ++k) { const auto t = std::chrono::steady_clock::now(); volatile long long s = std::accumulate(c.begin(), c.end(), 0LL); (void)s; best = std::min(best, std::chrono::duration<double, std::nano>(std::chrono::steady_clock::now() - t).count() / c.size()); } return best; }
int main() { const int n = 2'000'000; std::mt19937 r(1); std::vector<int> v(n); for (int& x : v) x = int(r() >> 1); std::deque<int> d(v.begin(), v.end()); std::list<int> l(v.begin(), v.end());
    std::cout << "ns per element: vector " << ns(v) << ", deque " << ns(d) << ", list allocated in order " << ns(l); l.sort(); std::cout << ", list after sort() " << ns(l) << '\n'; }
