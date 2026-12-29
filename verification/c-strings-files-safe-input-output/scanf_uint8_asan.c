#include <stdint.h>
#include <stdio.h>
int main(void) { uint8_t day = 0; sscanf("1", "%d", (int *)&day); printf("%d\n", day); return 0; }
