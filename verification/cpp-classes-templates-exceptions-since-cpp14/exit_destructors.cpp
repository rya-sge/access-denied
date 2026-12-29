// std::exit destroys static objects, not automatic ones; return from main does both.
#include <cstdio>
#include <cstdlib>
struct T { const char* n; ~T() { std::printf("destroyed: %s\n", n); } };
T global{"static"};
int main(int argc, char**) {
    T local{"automatic"};
    if (argc > 1) std::exit(0);
    return 0;
}
