#pragma once
#include "Rules.h"
#include <algorithm>

namespace ob::backers {
struct Offer { const char* name; const char* terms; };
inline constexpr Offer offers[] = {
 {"Water and Power — Lien holiday", "No 20% lien payment on the next 40,000 cr you earn. 5% of metered production pays down up to 8,000 cr of debt. Company +1, independent -1."},
 {"Cooperative — Spare rig", "Take three frames and a motor. Supply one circuit for a distress relay when the beacons go on or lose 10% on board orders for 24 hours. Cooperative +1, company -1."},
 {"Kent — Off the register", "Six tonnes of platinum ore in the Drift. I’ll mark the rock. Until the beacons work, a tow costs 20% of your cash unless you share with the crew. Independent +1, Cooperative -1."},
 {"Dock — Hull cover", "Three free hull repairs. The insurer takes 5% of refined sales until you cancel or use all three repairs. Your insurer gains one point."}
};
inline constexpr Offer routes[] = {
 {"Ceres Water and Power", "Board pay +15%. Furnace and smelter speed +25%. Repairs cost 25% less."},
 {"Ceres Cooperative", "Free tows. Assembly and fabrication +25%. Drone plans −25%. Crews mend 0.2% an hour. Ore prices −10%."},
 {"Independent", "Two extra tonnes of cargo space. Rare and better ore pays 15% more. Standard tow and repair fees."}
};
inline bool Available(const State& s, int i) {
 // Shared builds can finish the beacon line well before hour 180.
 return i >= 0 && i < 4 && !s.phase && (s.hours >= 180 || Has(s,U::Smelting)) && !s.bargains[i] && (i || s.lien > 0);
}
// Keep replies separate so old investigations count without a save migration.
inline int Standing(const State& s, int f) {
 int n = s.standing[f];
 if (s.inquiry[0]) n += (s.inquiry[0] == 1 ? 1 : -1) * (f == 0 ? 1 : f == 1 ? -1 : 0);
 if (s.inquiry[1]) n += (s.inquiry[1] == 2 ? 1 : -1) * (f == 0 ? 1 : f == 2 ? -1 : 0);
 return std::clamp(n,-3,3);
}
inline const char* Refusal(const State& s, int f) {
 if (Standing(s,f) > -2) return nullptr;
 if (f == 0) return "Water and Power refused credit after you went around the registry.";
 if (f == 1) return "The crews won’t cover an off-register boat that sent for the tape instead of Ivo.";
 return "The company meter and public filing rule out a private charter.";
}
inline bool Sign(State& s, int id) {
 if (!s.phase || s.backer || id < 1 || id > 3 || Refusal(s,id-1)) return false;
 s.backer = id;
 if (id == 1) for (auto& c : s.board) c.reward *= 1.15;
 return true;
}
bool Answer(State&, int index, int choice); // 1 accept, 2 decline, 3 Cooperative cover
inline bool RelayDue(const State& s) { return s.phase && s.bargains[1] == 1 && !s.relayReply; }
inline bool Relay(State& s, bool supply) {
 if (!RelayDue(s)) return false;
 auto& stock = s.store[int(Item::Circuit)];
 if (supply && stock < 1) return false;
 if (supply) --stock;
 else s.relayUntil = s.hours + 24;
 s.relayReply = supply ? 1 : 2;
 return true;
}
inline double Pay(const State& s, const Contract& c) { return c.reward * (s.hours < s.relayUntil ? .9 : 1.); }
inline double Credits(const State& s, U u) {
 const bool drone = u == U::CatchDrones || u == U::HaulDrones || u == U::RepairDrones;
 return Unlocks[int(u)].credits * (s.backer == 2 && drone ? .75 : 1.);
}
inline bool EndCover(State& s) {
 if (!s.freeRepairs) return false;
 s.freeRepairs = 0;
 return true;
}
inline void Meter(State& s, double value) {
 if (s.bargains[0] != 1) return;
 const double eligible = std::clamp(160000. - s.metered,0.,value);
 s.metered += value;
 s.lien = std::max(0.,s.lien - .05 * eligible);
}
inline double Spot(const State& s, Item i) {
 if (int(i) < NRaw) {
  if (s.backer == 2) return .9;
  if (s.backer == 3 && Items[int(i)].tier >= Tier::Rare) return 1.15;
 }
 return s.freeRepairs && i >= Item::Water && i < Item::Frame ? .95 : 1.;
}
}
