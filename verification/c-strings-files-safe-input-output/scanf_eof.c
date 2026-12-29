#include <stdio.h>
int main(void) {
    int i = 0, n = 0;
    printf("empty input: %d, EOF is %d\n", sscanf("", "%d", &i), EOF);
    printf("no match: %d\n", sscanf("abc", "%d", &i));
    int r = sscanf("12 rest", "%d%n", &i, &n);
    printf("%%n: return value %d, stored %d\n", r, n);
    return 0;
}
