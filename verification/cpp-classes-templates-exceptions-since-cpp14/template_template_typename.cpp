// typename for a template template parameter (C++17).
template <typename T, template <typename> typename C> struct Pile { C<T> data; };
template <typename T> struct Box { T t; };
int main() { Pile<int, Box> p{}; return p.data.t; }
