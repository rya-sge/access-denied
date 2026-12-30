// Complete game tree of tic-tac-toe: number of games, value, and work saved by alpha-beta.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <set>
using Board = std::array<int, 9>;   // +1 for X, -1 for O, 0 for an empty square
static bool wins(const Board& b, int p) {
    static constexpr int L[8][3] = {{0,1,2},{3,4,5},{6,7,8},{0,3,6},{1,4,7},{2,5,8},{0,4,8},{2,4,6}};
    for (const auto& l : L) if (b[l[0]] == p && b[l[1]] == p && b[l[2]] == p) return true;
    return false;
}
static std::uint64_t x_wins, o_wins, draws, visited; static std::set<Board> positions;
static void play(Board& b, int p, int filled) {
    positions.insert(b);
    if (wins(b, -p)) { ++(p == 1 ? o_wins : x_wins); return; }
    if (filled == 9) { ++draws; return; }
    for (int& c : b) if (c == 0) { c = p; play(b, -p, filled + 1); c = 0; }
}
static int negamax(Board& b, int p, int filled) {
    ++visited; if (wins(b, -p)) return -1; if (filled == 9) return 0;
    int best = -2; for (int& c : b) if (c == 0) { c = p; best = std::max(best, -negamax(b, -p, filled + 1)); c = 0; }
    return best;
}
static int alphabeta(Board& b, int p, int filled, int alpha, int beta) {
    ++visited; if (wins(b, -p)) return -1; if (filled == 9) return 0;
    for (int& c : b) if (c == 0) {
        c = p; const int score = -alphabeta(b, -p, filled + 1, -beta, -alpha); c = 0;
        alpha = std::max(alpha, score); if (alpha >= beta) break;
    }
    return alpha;
}
int main() {
    Board b{}; play(b, 1, 0);
    std::cout << "games: X wins " << x_wins << ", O wins " << o_wins << ", draws " << draws << ", total " << x_wins + o_wins + draws
              << "; distinct positions " << positions.size() << '\n';
    visited = 0; const int v = negamax(b, 1, 0); const auto full = visited;
    visited = 0; const int w = alphabeta(b, 1, 0, -1, 1);
    std::cout << "negamax value " << v << ", nodes " << full << "; alpha-beta value " << w << ", nodes " << visited << '\n';
    return !(x_wins == 131184 && o_wins == 77904 && draws == 46080 && v == 0 && w == 0);
}
