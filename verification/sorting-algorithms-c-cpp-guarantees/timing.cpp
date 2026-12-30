// Time of insertion sort and std::sort. Results depend on the machine; only the orders of magnitude are used.
#include <algorithm>
#include <chrono>
#include <iostream>
#include <random>
#include <vector>
template <class F> static double ms(F f) { const auto t = std::chrono::steady_clock::now(); f(); return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t).count(); }
static void insertion(std::vector<int>& v) { for (std::size_t i = 1; i < v.size(); ++i) { const int x = v[i]; std::size_t j = i; while (j && x < v[j-1]) { v[j] = v[j-1]; --j; } v[j] = x; } }
int main() { std::mt19937 r(5); for (int n : {50'000, 100'000, 1'000'000, 10'000'000}) { std::vector<int> a(n); for (int& x : a) x = int(r()); auto b = a, c = a;
    std::cout << "n=" << n; if (n <= 100'000) std::cout << " insertion " << ms([&] { insertion(b); }) << " ms";
    std::cout << " std::sort " << ms([&] { std::sort(a.begin(), a.end()); }) << " ms, std::stable_sort " << ms([&] { std::stable_sort(c.begin(), c.end()); }) << " ms\n"; } }
