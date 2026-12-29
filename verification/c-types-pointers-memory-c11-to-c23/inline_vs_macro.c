#define MIN_M(a, b) ((a) < (b) ? (a) : (b))
static inline int min_i(int a, int b) { return a < b ? a : b; }
int with_macro(int a, int b) { return MIN_M(a, b); }
int with_inline(int a, int b) { return min_i(a, b); }
