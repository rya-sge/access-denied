/* C23: underlying type of an enumeration, nullptr, constexpr array size. */
#include <stdio.h>
enum Colour : unsigned char { RED, GREEN, BLUE };
constexpr int max_items = 32;
int main(void) { int t[max_items]; int *p = nullptr; printf("size %zu, %zu elements, p null: %d\n", sizeof(enum Colour), sizeof t / sizeof t[0], p == nullptr); return 0; }
