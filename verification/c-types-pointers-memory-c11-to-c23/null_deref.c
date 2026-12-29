/* Dereferencing a null pointer is undefined: at -O2 the check after it is removed. */
int read_first(int *p) { int v = *p; if (!p) return -1; return v; }
