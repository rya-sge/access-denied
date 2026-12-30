/* A comparator that subtracts gives a wrong order once the difference leaves the range of int. */
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
static int by_subtraction(const void *a, const void *b) {
    return (int)((unsigned)*(const int *)a - (unsigned)*(const int *)b);   /* what a wrapping machine computes, without the undefined overflow */
}
static int by_comparison(const void *a, const void *b) {
    const int x = *(const int *)a, y = *(const int *)b;
    return (x > y) - (x < y);
}
int main(void) {
    int v[] = {INT_MIN, 10, 0, INT_MAX, -5}, w[] = {INT_MIN, 10, 0, INT_MAX, -5};
    qsort(v, 5, sizeof *v, by_subtraction); qsort(w, 5, sizeof *w, by_comparison);
    printf("subtraction:"); for (int i = 0; i < 5; i++) printf(" %d", v[i]);
    printf("\ncomparison: "); for (int i = 0; i < 5; i++) printf(" %d", w[i]);
    puts(""); return w[0] != INT_MIN || w[4] != INT_MAX;
}
