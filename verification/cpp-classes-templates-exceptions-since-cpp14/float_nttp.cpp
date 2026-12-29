template <double D> constexpr double twice = 2 * D;   // floating-point parameter: C++20
static_assert(twice<1.5> == 3.0);
int main() {}
