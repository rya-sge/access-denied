// What runs for each way to end the program: argument exit, quick, _Exit, or none (return).
#include <cstdio>
#include <cstdlib>
#include <cstring>
struct S { const char* n; ~S() { std::puts(n); std::fflush(stdout); } };
S global{"global destroyed"};
int main(int c, char** v) {
    std::atexit([] { std::puts("atexit function"); std::fflush(stdout); });
    std::at_quick_exit([] { std::puts("at_quick_exit function"); std::fflush(stdout); });
    S local{"local destroyed"};
    std::puts("end of main"); std::fflush(stdout);
    if (c > 1 && !std::strcmp(v[1], "exit")) std::exit(0);
    if (c > 1 && !std::strcmp(v[1], "quick")) std::quick_exit(0);
    if (c > 1 && !std::strcmp(v[1], "_Exit")) std::_Exit(0);
}
