// A constructor with one argument is an implicit conversion unless it is explicit (-DEXPLICIT).
struct Rectangle {
#ifdef EXPLICIT
    explicit
#endif
    Rectangle(double side) : s(side) {}
    double s;
};
double area(const Rectangle& r) { return r.s * r.s; }
int main() { return area(2.0) == 4.0 ? 0 : 1; }
