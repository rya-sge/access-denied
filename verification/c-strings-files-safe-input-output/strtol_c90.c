/* strtol and strtod were already in C90; strtof, strtold and strtoll came with C99. */
#include <stdlib.h>
int main(void) { return strtol("0", NULL, 10) != 0 || strtod("0", NULL) != 0.0; }
