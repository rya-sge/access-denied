#include <stdio.h>
struct S1 { double d; int i; char c2[3]; char c; };
struct S2 { char c; double d; int i; char c2[3]; };
int main(void) { printf("%zu %zu align %zu\n", sizeof(struct S1), sizeof(struct S2), _Alignof(struct S2)); return 0; }
