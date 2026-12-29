#include <stdio.h>
int main(void) { char *a = tmpnam(NULL); char *b = tmpnam(NULL); printf("same buffer: %s\n", a == b ? "yes" : "no"); return 0; }
