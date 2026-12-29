/* A 2D array whose dimensions are run-time parameters (C99). */
#include <stddef.h>
#include <stdio.h>
static int sum(size_t n, size_t p, int t[n][p]) {
    int s = 0;
    for (size_t i = 0; i < n; ++i) for (size_t j = 0; j < p; ++j) s += t[i][j];
    return s;
}
int main(void) { int t[2][3] = {{1, 2, 3}, {4, 5, 6}}; printf("%d\n", sum(2, 3, t)); return 0; }
