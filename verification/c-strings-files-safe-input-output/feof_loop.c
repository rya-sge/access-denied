/* feof becomes true only after a read has failed, so testing it first runs once too often. */
#include <stdio.h>
int main(void) {
    FILE *f = tmpfile(); if (!f) return 1;
    fputs("1 2 3 ", f); rewind(f);
    int v = 0, n = 0;
    while (!feof(f)) { if (fscanf(f, "%d", &v) != 1) v = v; ++n; }
    printf("while (!feof): %d passes for 3 numbers\n", n);
    rewind(f); n = 0; while (fscanf(f, "%d", &v) == 1) ++n;
    printf("while (fscanf == 1): %d passes\n", n);
    fclose(f); return 0;
}
