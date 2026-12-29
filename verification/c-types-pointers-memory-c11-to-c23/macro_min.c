#include <stdio.h>
#define min(a, b) ((a) < (b) ? (a) : (b))
int main(void) { int i = 0, j = 2; int m = min(i++, j++); printf("m=%d i=%d j=%d\n", m, i, j); return 0; }
