// Class template argument deduction (C++17).
template <typename T> struct CVector { T x, y; CVector(T a, T b) : x(a), y(b) {} };
int main() { CVector v(1, 2); return v.x + v.y == 3 ? 0 : 1; }
