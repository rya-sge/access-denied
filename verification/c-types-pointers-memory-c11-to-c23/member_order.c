/* Member order and padding, as printed in the article (x86-64 Linux). */
#include <stdio.h>
struct Bad  { char a; double x; char b; };
struct Good { double x; char a; char b; };
int main(void) { printf("Bad %zu, Good %zu\n", sizeof(struct Bad), sizeof(struct Good)); return 0; }
