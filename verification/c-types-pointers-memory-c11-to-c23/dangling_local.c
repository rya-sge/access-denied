int *f(void) { int i = 7; int *p = &i; return p; }
int main(void) { return f() == 0; }
