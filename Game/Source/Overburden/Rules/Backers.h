#pragma once
#include "Rules.h"
#include <algorithm>

namespace ob::backers {
struct Offer { const char* name; const char* terms; };
inline constexpr Offer offers[] = {
 {"Water and Power   /   Lien holiday", "No 20% lien payment on the next 40,000 cr you earn. The debt stays due. Water and Power meters yard output. Company +1, independent -1."},
 {"Cooperative   /   Spare rig", "Take three frames and a motor. Supply one circuit for a distress relay when the beacons go on or lose 10% on board orders for 24 hours. Cooperative +1, company -1."},
 {"Kent   /   Off the register", "Six tonnes of platinum ore in the Drift. I’ll mark the rock. Until the beacons work, a tow costs 20% of your cash unless you share with the crew. Independent +1, Cooperative -1."},
 {"Dock   /   Hull cover", "Three free hull repairs. The insurer takes 5% of refined sales until the third repair. Your insurer gains one point."}
};
inline constexpr Offer routes[] = {
 {"Ceres Water and Power", "Board orders pay 15% more. Dock repairs cost 25% less. No Cooperative tow cover."},
 {"Ceres Cooperative", "Free tows. Drone plans cost 25% less in credits. Yard crews mend 0.2% per hour. Raw ore sells for 10% less."},
 {"Independent", "Rare or better ore sells for 15% more. No backer takes a cut. Pay the usual tow and repair rates."}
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
inline double Spot(const State& s, Item i) {
 if (int(i) < NRaw) {
  if (s.backer == 2) return .9;
  if (s.backer == 3 && Items[int(i)].tier >= Tier::Rare) return 1.15;
 }
 return s.freeRepairs && i >= Item::Water && i < Item::Frame ? .95 : 1.;
}
}
