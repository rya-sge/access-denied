// The slide's square("Hello") example with an explicit contract (C++20).
template <typename T>
concept Multipliable = requires(T a) { a * a; };
template <Multipliable T> auto square(T a) { return a * a; }
int main() { square(5); square("Hello"); }
