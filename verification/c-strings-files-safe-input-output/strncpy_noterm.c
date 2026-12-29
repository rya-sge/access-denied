#include <stdio.h>
#include <string.h>
int main(void) {
    char d[5];
    strncpy(d, "Hello", sizeof d);
    printf("terminated: %s\n", memchr(d, '\0', sizeof d) ? "yes" : "no");
    char e[5];
    int need = snprintf(e, sizeof e, "%s", "Hello");
    printf("snprintf: \"%s\", needed %d, truncated: %s\n", e, need, need >= (int)sizeof e ? "yes" : "no");
    return 0;
}
