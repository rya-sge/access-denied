/* alloca memory is released when the function returns, not at the end of the block. */
#include <alloca.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    char *p;
    { p = alloca(16); strcpy(p, "still here"); }
    { char other[64]; memset(other, 'x', sizeof other); printf("%c %s\n", other[0], p); }
    size_t grown = 0; char *first = NULL;
    for (int i = 0; i < 1000; ++i) { char *q = alloca(1024); q[0] = 1; if (!first) first = q; grown = (size_t)(first - q); }
    printf("stack grown by %zu bytes in the loop\n", grown);
    return 0;
}
