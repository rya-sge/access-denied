// The two pointer types are distinct since C++17, identical before.
#include <type_traits>
static_assert(!std::is_same<void (*)(), void (*)() noexcept>::value, "same type");
int main() {}
