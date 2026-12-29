/* Only char and short members: padding to 2 bytes, not to the 8-byte word. */
#include <stdio.h>
struct Small { char a; short b; char c; };
int main(void) { printf("Small %zu, align %zu\n", sizeof(struct Small), _Alignof(struct Small)); return 0; }
