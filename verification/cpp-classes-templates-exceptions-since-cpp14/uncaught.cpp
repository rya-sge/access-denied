// Without a matching handler, GCC calls std::terminate without destroying the local object.
#include <cstdio>
#include <cstdlib>
#include <exception>
struct Local { ~Local() { std::puts("local destroyed"); } };
int main() { std::set_terminate([] { std::puts("terminate"); std::fflush(stdout); std::_Exit(0); }); Local l; throw 1; }
