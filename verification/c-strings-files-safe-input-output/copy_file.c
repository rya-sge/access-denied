/* The slide's copy loop with every result checked. */
#include <stdio.h>
#include <stdlib.h>
static int copy_file(const char *from, const char *to) {
    FILE *in = fopen(from, "rb");
    if (!in) return -1;
    FILE *out = fopen(to, "wbx");                            /* refuse to overwrite */
    if (!out) { fclose(in); return -1; }
    unsigned char buf[4096];
    size_t n;
    int result = 0;
    while ((n = fread(buf, 1, sizeof buf, in)) > 0)
        if (fwrite(buf, 1, n, out) != n) { result = -1; break; }
    if (ferror(in)) result = -1;
    fclose(in);
    if (fclose(out) != 0) result = -1;                       /* the last flush can fail */
    return result;
}
int main(int argc, char **argv) {
    if (argc < 2) return EXIT_FAILURE;
    printf("first copy: %d\n", copy_file("copy_file.c", argv[1]));
    printf("second copy: %d\n", copy_file("copy_file.c", argv[1]));
    return EXIT_SUCCESS;
}
