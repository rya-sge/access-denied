/* while (getchar() != '\n'); never ends once end of file is reached: bounded here. */
#include <stdio.h>
int main(void) {
    int n = 0;
    while (getchar() != '\n' && n < 1000000) ++n;
    printf("unchecked loop: %d iterations without a newline\n", n);
    int c; n = 0;
    while ((c = getchar()) != '\n' && c != EOF) ++n;
    printf("fixed loop: %d\n", n);
    return 0;
}
