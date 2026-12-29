#include <stdio.h>
#include <stdlib.h>
int main(void) { void *p = malloc(8); void *q = realloc(p, 0); printf("realloc(p, 0) returned %s\n", q ? "non-null" : "null"); return 0; }
