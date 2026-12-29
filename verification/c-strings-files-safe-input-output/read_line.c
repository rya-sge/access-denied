/* fgets with removal of the newline; a line that is too long is discarded and reported. */
#include <stdio.h>
#include <string.h>
enum line_status { LINE_OK, LINE_TOO_LONG, LINE_END };
static enum line_status read_line(char *buf, int size, FILE *in) {
    if (fgets(buf, size, in) == NULL) return LINE_END;       /* end of file or error */
    const size_t len = strcspn(buf, "\n");
    if (buf[len] == '\n') { buf[len] = '\0'; return LINE_OK; }
    int c = fgetc(in);
    if (c == '\n' || (c == EOF && !ferror(in))) return LINE_OK;   /* exact fit, or last line */
    while (c != '\n' && c != EOF) c = fgetc(in);             /* discard the rest */
    return ferror(in) ? LINE_END : LINE_TOO_LONG;
}
static void show(const char *text) {
    static const char *const names[] = {"ok", "too long", "end"};
    FILE *f = tmpfile(); if (!f) return;
    fputs(text, f); rewind(f);
    char b[8]; enum line_status s;
    do { s = read_line(b, sizeof b, f); printf("%s \"%s\"; ", names[s], s == LINE_OK ? b : ""); } while (s != LINE_END);
    puts(""); fclose(f);
}
int main(void) { show("Ada\na much longer line\nlast"); show("1234567\n7654321"); show("last line too long"); return 0; }
