// What to look forward to, worked out from the state and never stored: something near, something for tonight and something for the weeks. Plain C++, no Unreal types.
#pragma once
#include "Rules.h"
namespace ob {
enum class AimKind : uint8_t { Tool, Thing, Place, Rock, Record };  // how you cut and fly, something standing in the yard, somewhere to go, a rock with a name, what your own hands have done
constexpr const char* KindNames[] = {"For the ship", "For the yard", "Farther out", "On the chart", "By hand"};
struct Aim { AimKind kind = AimKind::Tool; std::string name, gives, left; double progress = 0, loads = 0; bool ready = false; int page = 0, row = -1; };  // name: what it is. gives: what it changes. left: what is still missing, "" when ready. loads: trips like your last few, about. page: 0 none, 1 workshop, 2 charter, 3 Awning, 4 Works, 5 named rocks, 6 benches, 7 finds, callers and builds; row: which one there
struct Aims { Aim near, middle, far; };  // three different kinds while there are three kinds left. An empty name: nothing left there
std::vector<Aim> Reachable(const State&);  // all that can be worked towards now, nearest first
Aims Ahead(const State&); Aims Ahead(const std::vector<Aim>&);
std::string OneMore(const State&);  // "One more load buys the glassworks." Empty when it would not be true. Meant for the dock: it tries out a load like your last few on a copy of the state
struct Made_ { enum What : uint8_t { Deed_, Rank, First, Load, Row, Built } what; int row; std::string name, text, leaves; };  // leaves: what now stands in the yard, or "". Built: the crew or a caller has finished, row in Life, or -1 for one from Strays.h
std::vector<Made_> SinceDock(const State&);  // what was done on the last trip and in the yard after it, the weightiest first. Empties when the ship next burns
}  // namespace ob
