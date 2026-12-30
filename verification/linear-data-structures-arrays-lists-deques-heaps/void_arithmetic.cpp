#include <cstddef>
void* element(void* data, std::size_t i) { return data + i * sizeof(int); }   // arithmetic on void* is a GNU extension
int main() { int t[2]{}; return element(t, 1) != &t[1]; }
