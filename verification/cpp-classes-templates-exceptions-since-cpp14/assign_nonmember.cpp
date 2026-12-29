struct X { int v; };
X& operator=(X& a, int b) { a.v = b; return a; }   // ill-formed: must be a member
int main() {}
