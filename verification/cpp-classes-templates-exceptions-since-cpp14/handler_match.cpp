// Which handler matches: no arithmetic conversion, but Derived* converts to Base*.
#include <cstdio>
struct Base { virtual ~Base() = default; };
struct Derived : Base {};
int main() {
    try { throw 1; } catch (double) { std::puts("double"); } catch (...) { std::puts("int not caught by double"); }
    static Derived d;
    try { throw &d; } catch (Base*) { std::puts("Derived* caught by Base*"); }
}
