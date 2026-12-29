/* Same loop as feof_loop.c on "1 2 3" without a final space: the last read meets the end. */
#include <stdio.h>
int main(void) { FILE *f = tmpfile(); if (!f) return 1; fputs("1 2 3", f); rewind(f); int v = 0, n = 0; while (!feof(f)) { if (fscanf(f, "%d", &v) != 1) v = 0; ++n; } printf("passes: %d\n", n); fclose(f); return 0; }
