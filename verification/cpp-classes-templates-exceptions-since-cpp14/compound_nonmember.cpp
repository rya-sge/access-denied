// operator+= may be a non-member function; operator= may not.
struct X { int v; };
X& operator+=(X& a, const X& b) { a.v += b.v; return a; }
int main() { X a{1}, b{2}; a += b; return a.v == 3 ? 0 : 1; }
