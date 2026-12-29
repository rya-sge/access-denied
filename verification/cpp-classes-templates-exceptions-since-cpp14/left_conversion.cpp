// A non-member operator+ converts its left operand; a member one does not (-DMEMBER).
struct Fraction {
    int n;
    Fraction(int v) : n(v) {}
#ifdef MEMBER
    Fraction operator+(const Fraction& o) const { return n + o.n; }
#endif
};
#ifndef MEMBER
Fraction operator+(const Fraction& a, const Fraction& b) { return a.n + b.n; }
#endif
int main() { Fraction f(2); return (1 + f).n == 3 ? 0 : 1; }
