#pragma once
#include "Rules.h"

namespace ob::casework {
// Stockpiling and deliveries are always allowed. Commissioning the next
// structure reveals a new field and must wait for the preceding discovery.
inline const char* Commission(int phase, int job) {
 if (phase == 1 && job < 14) return "Finish the sail and secure the yard before opening the repair dock.";
 if (phase == 2 && job < 17) return "Bring back a sample from eleven and leave a working rig before opening the relay.";
 if (phase == 3 && job < 20) return "Bring Rosa ice from fourteen before switching on the mirror.";
 return nullptr;
}

inline const char* BeforeCut(const Site& t, int job) {
 if (t.mark == 6 && job < 10) return t.heard < 4 ? "Sound six four times before cutting." : "Listen to the last echo.";
 if (t.mark == 11 && job < 15) return "Report to Rosa before opening eleven.";
 if (t.mark == 14 && job < 19) return t.heard < 4 ? "Sound fourteen four times before cutting." : "Listen to the last echo.";
 return nullptr;
}

inline int Target(int job) { return job == 15 ? 11 : job == 19 ? 14 : 0; }
inline bool Returning(const State& s, int job) {
 return s.sampleMark && s.sampleMark == Target(job);
}

// Record what actually fit. A full hold can reject ice even when a more
// valuable mineral from the same piece went aboard.
inline double Collect(State& s, int job, int site, const Piece& ore, bool drone) {
 const double ice = s.hold[int(Item::Ice)];
 const double fraction = Take(s,ore,drone);
 const int mark = Target(job);
 if (fraction > 0 && mark && site >= 0 && site < int(s.sites.size()) &&
     s.sites[site].mark == mark && (mark != 14 || s.hold[int(Item::Ice)] > ice))
  s.sampleMark = mark;
 return fraction;
}
}
