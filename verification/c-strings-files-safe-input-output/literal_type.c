/* In C a string literal has type char[N]; writing to it is undefined all the same. */
#include <stdio.h>
#define KIND(x) _Generic((x), char *: "char *", const char *: "const char *")
int main(void) { printf("%s, sizeof %zu\n", KIND("Hello"), sizeof "Hello"); return 0; }
