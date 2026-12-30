// A tree owned by std::unique_ptr is destroyed recursively: a degenerate one exhausts the stack.
#include <cstdlib>
#include <iostream>
#include <memory>
struct Node { int key; std::unique_ptr<Node> left, right; };
int main(int argc, char** argv) { const int n = argc > 1 ? std::atoi(argv[1]) : 1000; std::unique_ptr<Node> root; for (int i = n; i > 0; --i) { auto p = std::make_unique<Node>(); p->key = i; p->right = std::move(root); root = std::move(p); } std::cout << "chain of " << n << " nodes built" << std::endl; 
    if (argc > 2) while (root) root = std::move(root->right);   // iterative destruction of the chain
    root.reset(); std::cout << "destroyed" << std::endl; }
