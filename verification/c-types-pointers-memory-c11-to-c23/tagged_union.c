/* Tagged union with an anonymous member (C11) and an enum tag. */
#include <stdio.h>
struct Number { enum { INT_KIND, DOUBLE_KIND } kind; union { int i; double d; }; };
static void print_number(struct Number n) { switch (n.kind) { case INT_KIND: printf("%d\n", n.i); break; case DOUBLE_KIND: printf("%g\n", n.d); break; } }
int main(void) { print_number((struct Number){.kind = INT_KIND, .i = 3}); print_number((struct Number){.kind = DOUBLE_KIND, .d = 2.5}); return 0; }
