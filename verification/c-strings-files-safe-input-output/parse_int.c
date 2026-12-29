/* The strtol pattern of the article: every failure is told apart. */
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
static bool parse_int(const char *text, int *out) {
    char *end = NULL;
    errno = 0;
    const long value = strtol(text, &end, 10);
    if (end == text || *end != '\0') return false;          /* no digits, or trailing characters */
    if (errno == ERANGE || value < INT_MIN || value > INT_MAX) return false;
    *out = (int)value;
    return true;
}
int main(void) {
    const char *cases[] = {"42", "-7", "", "12abc", "99999999999999999999"};
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        int v = 0;
        const bool ok = parse_int(cases[i], &v);
        printf("\"%s\": %s %d\n", cases[i], ok ? "accepted" : "rejected", v);
    }
    return 0;
}
