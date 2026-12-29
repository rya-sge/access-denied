/* The slide's getBirthDay(): "%d" writes an int through the address of a uint8_t. */
#include <stdint.h>
#include <stdio.h>
struct Date { uint8_t day; uint8_t month; int year; };
int main(void) {
    struct Date d = {0, 0xAA, 0};
    sscanf("1", "%d", &d.day);
    printf("day=%d month=%#x\n", d.day, d.month);
    return 0;
}
