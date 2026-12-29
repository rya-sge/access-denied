/* Overflow-checked size (C23 stdckdint.h) and calloc. */
#include <stdckdint.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
int main(void) { size_t n = SIZE_MAX / 4, bytes;
  printf("ckd_mul overflow: %d\n", ckd_mul(&bytes, n, sizeof(double)));
  printf("calloc: %s\n", calloc(n, sizeof(double)) ? "allocated" : "NULL"); return 0; }
