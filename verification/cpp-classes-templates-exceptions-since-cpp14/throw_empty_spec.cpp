void f() throw();   // removed in C++20, still accepted by GCC 15 and Clang 21
void f() throw() {}
int main() { f(); }
