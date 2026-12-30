// Two-stack evaluation of a fully parenthesised expression, and evaluation of postfix notation.
#include <iostream>
#include <sstream>
#include <stack>
#include <string>
static double apply(double a, char op, double b) { return op == '+' ? a + b : op == '-' ? a - b : op == '*' ? a * b : a / b; }
static double pop(std::stack<double>& s) { const double x = s.top(); s.pop(); return x; }
static double infix(const std::string& e, bool swapped) { std::stack<double> val; std::stack<char> ops; std::istringstream in(e); std::string t;
    while (in >> t) { if (t == "(") continue; if (t == ")") { const double second = pop(val), first = pop(val); const char op = ops.top(); ops.pop(); val.push(swapped ? apply(second, op, first) : apply(first, op, second)); }
        else if (t.size() == 1 && std::string("+-*/").find(t[0]) != std::string::npos) ops.push(t[0]); else val.push(std::stod(t)); } return pop(val); }
static double postfix(const std::string& e) { std::stack<double> val; std::istringstream in(e); std::string t;
    while (in >> t) if (t.size() == 1 && std::string("+-*/").find(t[0]) != std::string::npos) { const double second = pop(val), first = pop(val); val.push(apply(first, t[0], second)); } else val.push(std::stod(t)); return pop(val); }
int main() { const double a = infix("( 1 + ( ( 2 + 3 ) * ( 4 * 5 ) ) )", false), b = infix("( 7 - 2 )", false), c = infix("( 7 - 2 )", true), d = postfix("1 2 3 + 4 5 * * +"), e = postfix("7 2 -");
    std::cout << "infix " << a << ", postfix " << d << "; 7 - 2 = " << b << ", with the operands popped in the wrong order " << c << ", postfix " << e << '\n'; return !(a == 101 && d == 101 && b == 5 && c == -5 && e == 5); }
