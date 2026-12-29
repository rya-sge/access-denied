// tab[size++] = val breaks the class invariant when the assignment throws.
#include <cstdio>
#include <stdexcept>
struct T { bool bad = false; T() = default; T(bool b) : bad(b) {}
  T& operator=(const T& o) { if (o.bad) throw std::runtime_error("copy"); return *this; } };
struct Broken { T tab[4]; unsigned size = 0; void push(const T& v) { tab[size++] = v; } };
struct Fixed  { T tab[4]; unsigned size = 0; void push(const T& v) { tab[size] = v; ++size; } };
int main() {
    Broken b; Fixed f;
    try { b.push(T(true)); } catch (const std::exception&) {}
    try { f.push(T(true)); } catch (const std::exception&) {}
    std::printf("broken size=%u fixed size=%u\n", b.size, f.size);
}
