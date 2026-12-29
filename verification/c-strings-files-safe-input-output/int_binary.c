/* int n = 123 written with fwrite is sizeof(int) bytes, not one. */
#include <stdio.h>
int main(void) {
    FILE *f = tmpfile(); int n = 123; if (!f) return 1;
    fwrite(&n, sizeof n, 1, f); long bin = ftell(f); rewind(f);
    int c; printf("binary (%ld bytes):", bin); while ((c = fgetc(f)) != EOF) printf(" %02x", c);
    fclose(f); f = tmpfile(); if (!f) return 1;
    fprintf(f, "%d", n); printf("\ntext: %ld bytes\n", ftell(f)); fclose(f); return 0;
}
