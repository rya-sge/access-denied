/* Growing a block without losing it when realloc fails. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static int grow(int **data, size_t *capacity) {
    const size_t wanted = *capacity ? *capacity * 2 : 8;
    if (wanted > SIZE_MAX / sizeof **data) return -1;
    int *bigger = realloc(*data, wanted * sizeof **data);
    if (!bigger) return -1;                                   /* *data is still valid and still owned */
    *data = bigger; *capacity = wanted; return 0;
}
int main(void) { int *d = NULL; size_t cap = 0; for (int i = 0; i < 3; ++i) if (grow(&d, &cap)) return 1; printf("%zu\n", cap); free(d); return 0; }
