constexpr unsigned long long factorial(unsigned n) {   // loop in constexpr: C++14
    unsigned long long r = 1;
    for (unsigned i = 2; i <= n; ++i) r *= i;
    return r;
}
static_assert(factorial(10) == 3628800, "computed at compile time");
int main() {}
