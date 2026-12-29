#include <inttypes.h>
#include <stdio.h>
struct Date { uint8_t day; uint8_t month; int year; };
int main(void) {
    struct Date d = {0, 0xAA, 0};
    if (sscanf("1", "%" SCNu8, &d.day) != 1) return 1;
    printf("day=%d month=%#x\n", d.day, d.month);
    return 0;
}
