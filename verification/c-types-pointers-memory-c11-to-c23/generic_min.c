/* Type-generic min without double evaluation: inline functions and _Generic (C11). */
#include <stdio.h>
static inline int min_int(int a, int b) { return a < b ? a : b; }
static inline double min_double(double a, double b) { return a < b ? a : b; }
#define MIN(a, b) _Generic((a) + (b), int: min_int, double: min_double)((a), (b))
int main(void) { int i = 0, j = 2; int m = MIN(i++, j++); printf("m=%d i=%d j=%d %.1f\n", m, i, j, MIN(1.5, 2)); return 0; }
