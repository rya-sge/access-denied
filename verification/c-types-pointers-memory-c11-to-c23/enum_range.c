/* An enumeration does not restrict the values of its variables. */
#include <stdio.h>
enum Colour { YELLOW, RED, BLUE, GREEN };
int main(void) { enum Colour c = 42; printf("%d\n", c); return 0; }
