// Prints the short traces quoted in the article and compares them with the quoted text.
#include <iostream>
#include <sstream>
#include <string>
#include <utility>
static std::ostringstream out;
static void process(const std::string& s) { out << s << ' '; }
static void wrong(std::string& s, std::size_t n) {
    if (n == 1) { process(s); return; }
    for (std::size_t i = 0; i < n; ++i) { std::swap(s[i], s[n - 1]); wrong(s, n - 1); }
}
static void heap(std::string& s, std::size_t n) {
    if (n == 1) { process(s); return; }
    heap(s, n - 1);
    for (std::size_t i = 0; i + 1 < n; ++i) { std::swap(s[n % 2 == 0 ? i : 0], s[n - 1]); heap(s, n - 1); }
}
static bool check(const std::string& expected) {
    const std::string got = out.str(); out.str(""); std::cout << got << '\n'; return got == expected;
}
int main() {
    bool ok = true; std::string s = "abc";
    wrong(s, 3); ok = check("bca bca abc abc bac bac ") && ok;
    s = "abc"; heap(s, 3); ok = check("abc bac cab acb bca cba ") && ok;
    for (unsigned k = 1; k < 8; ++k) out << (k & (k - 1)) % 3 << "->" << ((k | (k - 1)) + 1) % 3 << ' ';   // Hanoi, 3 discs
    ok = check("0->2 0->1 2->1 0->2 1->0 1->2 0->2 ") && ok;
    return !ok;
}
