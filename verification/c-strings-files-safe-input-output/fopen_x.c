#include <stdio.h>
int main(int argc, char **argv) { if (argc < 2) return 2;
  FILE *f = fopen(argv[1], "wx"); printf("first: %s\n", f ? "created" : "refused"); if (f) fclose(f);
  f = fopen(argv[1], "wx"); printf("second: %s\n", f ? "created" : "refused"); if (f) fclose(f); return 0; }
