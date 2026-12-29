// One defaulted <=> gives all six comparisons (C++20).
#include <compare>
struct Date { int y, m, d; auto operator<=>(const Date&) const = default; };
int main() { Date a{2020, 1, 2}, b{2020, 2, 1};
  return (a < b && a <= b && b > a && b >= a && a != b && !(a == b)) ? 0 : 1; }
