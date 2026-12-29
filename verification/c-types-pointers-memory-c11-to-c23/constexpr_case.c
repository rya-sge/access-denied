int main(void) { int i = 2; constexpr int C = 2; switch (i) { case C: return 0; default: return 1; } }
