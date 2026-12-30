#include <sstream>
#include "../Game/Source/Overburden/Rules/Goals.cpp"  // the source, so that Rules.cpp is still the only other file to build
#include <cmath>
#include <cstdio>
#include <functional>
#include <limits>
#include <map>
#include <vector>
using namespace ob; int fails = 0;
#include "old_save.h"
#include "early.h"
// what a player will be able to buy once the models and pages are in. The Albatross and the Roc have no rule yet.
static bool Open(int i) { const U x = U(i); return Unlocks[i].playable || x == U::Specialist || x == U::Auk || x == U::Tern || x == U::Pelican || x == U::Works; }
#define CHECK(x) do { if (!(x)) { fails++; printf("FAIL %d: %s\n", __LINE__, #x); } } while (0)
#include "late.h"
#include "goals.h"
#include "life.h"
#include "inquiry.h"
#include "backers.h"
#include "investigation.h"
int main() {
 { // An empty wallet cannot create propellant. A sale can pay for another launch.
   State s;
   s.cash = s.fuel = 0;
   s.store[int(Item::Propellant)] = 2;
   s.keep[int(Item::Propellant)] = 1;
   CHECK(PaidRefuel(s) == 1);
   CHECK(s.fuel == 1 && s.store[int(Item::Propellant)] == 1);
   CHECK(PaidRefuel(s) == 0 && s.fuel == 1);
   s.store[int(Item::IronOre)] = 1;
   Sell(s, Item::IronOre, 1);
   const double paid = s.cash;
   PaidRefuel(s);
   CHECK(paid > 0 && std::abs(s.fuel - 1 - paid / FuelPrice(s)) < 1e-8);
   CHECK(std::abs(s.cash) < 1e-8);
 }
 { // Slag glass cannot spend the press unlock, even one delivery at a time.
   State s;
   s.has[int(U::Fabrication)] = true;
   s.store[int(Item::Silicate)] = 10;
   int tested = 0;
   for (const auto& recipe : Recipes) if (recipe.out == Item::Glass && recipe.in[0].item == Item::Rock) {
     ++tested;
     s.store[0] = Unlocks[int(U::Sintering)].parts;
     CHECK(!HasInputs(s,recipe));
     s.store[0] += recipe.in[0].n;
     CHECK(HasInputs(s,recipe));
     s.has[int(U::Sintering)] = true;
     s.store[0] = recipe.in[0].n;
     CHECK(HasInputs(s,recipe));
   }
   CHECK(tested == 1);
 }
 { // A damaged yard needs repair steel even when the order is nearly complete.
   State s;
   s.phase = 2;
   for (int k=0; k<4; ++k) s.given[k] = Phases[s.phase].need[k].n;
   s.yard[0].health = 0;
   CHECK(OrderShortfall(s)[int(Item::Steel)] >= 1.5);
   s.store[int(Item::Steel)] = 1.5;
   CHECK(Mend(s,0));
   CHECK(OrderShortfall(s)[int(Item::Steel)] == 0);
 }
 InquiryTests();
 BackerTests();
 InvestigationTests();
 {
  State s;
  s.cash = 10000;
  s.hold[int(Item::IronOre)] = 4;
  CHECK(!ReturnWithOre(s,5,900));
  s.hold[int(Item::IronOre)] = FirstIron;
  CHECK(ReturnWithOre(s,5,900));
  s.hold.fill(0);
  s.hold[int(Item::Ice)] = 3;
  s.store[int(Item::Steel)] = 1;
  s.reserveShare = true;
  CHECK(!ReturnWithOre(s,8,2500));
  s.hold[int(Item::Ice)] = 3.3;
  CHECK(ReturnWithOre(s,8,2500) && !ReturnWithOre(s,9,2500));
  s.reserveShare = false;
  CHECK(!ReturnWithOre(s,8,2500));
  s.reserveShare = true;
  s.store[int(Item::Ice)] = 4;
  State saved;
  CHECK(LoadState(saved,Save(s)) && saved.reserveShare);
  const auto quote = CommonNet(saved,false);
  CHECK(quote > 0 && std::abs(SellCommon(saved,false)-quote)<1e-6);
  CHECK(saved.store[int(Item::Ice)]==3 && !HasInputs(saved,Recipes[0]));
  CHECK(Partner(saved) && !saved.reserveShare);
  s.cash = s.fuel = 0;
  s.store.fill(0);
  Refuel(s);
  CHECK(s.receivedAid);
 }
 { // The yard must not eat a motor while the Wren is en route to its first rig.
   State s;
   s.phase = 2;
   s.has[int(U::Outposts)] = s.has[int(U::StandingOrders)] = true;
   s.cash = RigCost;
   s.store[int(Item::Frame)] = 4;
   s.store[int(Item::Motor)] = 1;
   s.store[int(Item::Circuit)] = 3;
   s.keep[int(Item::Motor)] = .1;
   s.sites[1].heard = 4;
   for (const auto& r : Recipes) if (r.out == Item::Drone && !r.alt) {
    CHECK(!HasInputs(s, r));
    Tick(s, .25);
    CHECK(s.store[int(Item::Motor)] == 1);
    CHECK(Settle(s,1));
    s.store[int(Item::Motor)] = .5;
    CHECK(HasInputs(s, r));
   }
 }
 {
   State s;
   for (const auto& r : Recipes) if (r.out == Item::CutHead && !r.alt) {
    for (auto q : r.in) if (q.n > 0) s.store[int(q.item)] = std::nextafter(q.n, 0.);
    CHECK(HasInputs(s,r));
    s.store[int(Item::Alloy)] -= .001;
    CHECK(!HasInputs(s,r));
   }
 }
 { // Workshop bills consume stock before the contract can use it.
   State s;
   s.queueOrder = true;
   s.queueJob = 8;
   const double tended = Pace(s,M::Retort);
   s.book.home = false;
   CHECK(tended == 2 * Pace(s,M::Retort));
   s.book.home = true;
   auto need = OrderShortfall(s);
   CHECK(need[int(Item::Steel)] == 10);
   CHECK(need[int(Item::Silicate)] == 4.5);
   s.reserveShare = true;
   s.store[int(Item::Ice)] = 3;
   CHECK(OrderShortfall(s)[int(Item::Ice)] == need[int(Item::Ice)]);
   s.reserveShare = false;
   s.store[int(Item::Ice)] = 0;
   s.store[int(Item::Steel)] = 10;
   s.store[int(Item::Silicate)] = 4.5;
   s.hold[int(Item::Ice)] = 7.06;
   CHECK(!ReturnWithOre(s,8,900));
   s.hold[int(Item::Ice)] = 7.6;
   CHECK(ReturnWithOre(s,8,900));
   s.hold.fill(0);
   s.store.fill(0);
   State restored;
   CHECK(LoadState(restored,Save(s)) && restored.queueJob == 8);
   s.phase = 1;
   s.queueJob = 12;
   need = OrderShortfall(s);
   CHECK(need[int(Item::Circuit)] == 2 && need[int(Item::Block)] == 0);
   CHECK(need[int(Item::Frame)] == 2);
   s.queueJob = 14;
   need = OrderShortfall(s);
   CHECK(std::abs(need[int(Item::Rock)] - 10.6) < 1e-6);
   s.has[int(U::TrimSaw)] = true;
   Piece stone{};
   stone[0] = 2;
   Take(s,stone);
   CHECK(s.hold[0] == 2);
   s.store[0] = 11;
   Take(s,stone);
   CHECK(s.hold[0] == 2.5);
   s.phase = 2;
   s.queueJob = 16;
   CHECK(OrderShortfall(s)[int(Item::Frame)] == 4);
   s.has[int(U::Outposts)] = true;
   CHECK(OrderShortfall(s)[int(Item::Frame)] == 3);
   s.store[int(Item::Frame)] = 3;
   CHECK(OrderShortfall(s)[int(Item::Frame)] == 0);
 }
 { // The beacon needs steel both directly and as an input to the frames.
   State s;
   auto need = OrderShortfall(s);
   CHECK(need[int(Item::Steel)] == 8 && need[int(Item::Glass)] == 1);
   CHECK(std::abs(need[int(Item::IronOre)] - 12.8) < 1e-6);
   s.store[int(Item::Frame)] = 2;
   CHECK(Give(s,2,1));
   s.store[int(Item::Steel)] = 4;
   s.store[int(Item::Water)] = 5;
   s.store[int(Item::Ice)] = 12;
   s.queueOrder = true;
   s.has[int(U::StandingOrders)] = true;
   s.keep[int(Item::Steel)] = 1;
   CHECK(Lead(s).find("Deliver") != std::string::npos);
   State restored;
   CHECK(LoadState(restored,Save(s)) && restored.queueOrder);
   Tick(restored, .1);
   CHECK(OrderShortfall(restored)[int(Item::Water)] == 0);
   for (int i = 0; i < 200; ++i) Tick(restored,.1);
   CHECK(restored.store[int(Item::Water)] == 6 && restored.store[int(Item::Steel)] == 4);
   for (int i = 0; i < 3; ++i) CHECK(Give(restored,i,100));
   CHECK(Advance(restored) && !restored.queueOrder);
   for (int phase = 1; phase < NPhases; ++phase) {
    if (phase > 1) MakeField(restored,phase);
    restored.phase = phase;
    const auto plan = OrderShortfall(restored);
    CHECK(plan[int(Item::IronOre)] > 0);
    if (phase == 3) {
     CHECK(plan[int(Item::Lonsdaleite)] > 0);
     CHECK(plan[int(Item::PgmOre)] > 0);
    }
   }
 }
 { // Shared orders spend actual stock once and carry partial deliveries forward.
   State s;
   MakeField(s, 0);
   CHECK(s.sites[2].saved && s.sites[2].rock == Rock::Icy);
   CHECK(s.sites[3].saved && s.sites[3].rock == Rock::Monolith);
   for (int i = 0; i < NPhases; ++i) {
     const auto& d = Shared[i];
     CHECK(d.fee < Phases[i].reward && !Items[int(d.ore.item)].buyable);
     s.store[int(d.part.item)] = d.part.n;
     for (int k = 0; k < 4; ++k)
       if (Phases[i].need[k].item == d.part.item) CHECK(Give(s, k, 1));
     CHECK(PartnerParts(s) == d.part.n - 1);
     s.store[int(d.ore.item)] = d.ore.n - .01;
     const auto before = Save(s);
     CHECK(!Partner(s) && Save(s) == before);
     s.store[int(d.ore.item)] = d.ore.n;
     const double net = TakeHome(s, d.fee), cash = s.cash;
     CHECK(Partner(s) && s.phase == i + 1 && !Partner(s));
     CHECK(s.cash == cash + net && s.store[int(d.ore.item)] == 0 && s.store[int(d.part.item)] == 0);
     CHECK(!Advance(s) && s.fieldsMade == std::min(NZones, i + 2));
   }
 }
 { // Quotes update as demand recovers, even with the same balance and cargo.
   State s;
   s.split = true;
   s.lien = 230;
   s.store[int(Item::IronOre)] = 11;
   s.store[int(Item::Silicate)] = 8;
   const double full = CommonNet(s, true);
   s.demand[int(Item::Silicate)] = .38;
   const double now = CommonNet(s, true);
   CHECK(now < full);
   CHECK(std::abs(SellCommon(s, true) - now) < 1e-7);
   CHECK(std::abs(s.store[int(Item::IronOre)] - 5.6) < 1e-8);
   const double manual = SaleNet(s, Item::IronOre, 8), before = s.cash;
   Sell(s, Item::IronOre, 8);
   CHECK(std::abs(s.cash - before - manual) < 1e-7);
 }
 { // Cross the market floor once in bulk and again in small parcels.
   State bulk;
   bulk.store[int(Item::Steel)] = 300;
   bulk.split = true;
   State lots = bulk;
   const double gross = Sell(bulk, Item::Steel, 300);
   double sum = 0;
   for (int i = 0; i < 60; ++i) sum += Sell(lots, Item::Steel, 5);
   CHECK(std::abs(gross - sum) < 1e-6);
   CHECK(std::abs(bulk.cash - lots.cash) < 1e-6);
   CHECK(std::abs(bulk.shared - lots.shared) < 1e-6);
   CHECK(bulk.demand[int(Item::Steel)] == .2);
 }
 for (bool split : {false, true}) for (double debt : {0., 150., 160000.}) {
   State s;
   s.split = split;
   s.lien = debt;
   const double gross = 10000, before = s.cash, crew = s.shared;
   const double quote = TakeHome(s, gross);
   CHECK(quote == (gross - std::min(2000., debt)) * (split ? .8 : 1.));
   Earn(s, gross);
   CHECK(s.cash - before == quote);
   CHECK(quote + (s.shared - crew) + (debt - s.lien) == gross);
 }
 { // Either defence can be the first one bought after nets.
   State s;
   s.cash = 12000;
   s.store[int(Item::Frame)] = 2;
   CHECK(!Unlock(s, U::Decoys));
   s.has[int(U::Netting)] = true;
   CHECK(Unlock(s, U::Decoys) && Allowed(s, M::Decoy) && !Has(s, U::WatchPost));
 }
 {
   State s;
   s.sites.resize(2);
   s.sites[0].heard = 4;
   s.sites[1] = s.sites[0];
   s.sites[1].tonnes += 40;
   CHECK(RigRun(s) == 1);
   s.sites[1].mark = 11;
   CHECK(RigRun(s) == 0);
   s.sites[0].sold = 0;
   CHECK(RigRun(s) == -1);
   s.sites[1].mark = 0;
   s.has[int(U::Outposts)] = true;
   s.cash = RigCost;
   s.store[int(Item::Frame)] = 3;
   s.store[int(Item::Motor)] = 1;
   CHECK(Settle(s, RigRun(s)) && RigRun(s) == -1);
 }
 for (int phase : {2, 3}) {
   State s, restored;
   s.phase = phase;
   s.given = phase == 2 ? std::array<double, 4>{20, 12, 4, 20} : std::array<double, 4>{8, 6, 60, 200};
   CHECK(LoadState(restored, Save(s)) && PhaseReady(restored));
   CHECK(Advance(restored) && !Advance(restored));
 }
 { // The delivery preview can quote each slot independently only if no cargo is counted twice.
   auto checkBill = [](const std::array<Stack, 4>& bill) {
     std::array<bool, NItems> used{};
     for (auto q : bill) if (q.n > 0) {
       CHECK(!used[int(q.item)]);
       used[int(q.item)] = true;
     }
   };
   for (const auto& phase : Phases) checkBill(phase.need);
   for (int i = 0; i < NSails; ++i) checkBill(SailNeed(i));
 }
 { // A save with the previous beacon order already delivered must still advance exactly once.
   State old, resumed;
   old.given = {20, 10, 4, 0};
   CHECK(LoadState(resumed, Save(old)));
   CHECK(PhaseReady(resumed));
   CHECK(Impact_(resumed).beacons == 1);
   CHECK(Advance(resumed));
   CHECK(resumed.phase == 1 && !Advance(resumed));
 }

 { State s;
   CHECK(MetalRun(s) == 1);
   s.sites[1].saved = false;
   CHECK(MetalRun(s) == -1);
   s.sites[1].saved = true;
   s.sites[1].outpost = true;
   CHECK(MetalRun(s) == -1);
   auto& ore = s.store[int(Item::IronOre)];
   ore = 2;
   CHECK(SellCommon(s, true) == 0 && ore == 2);
   ore = 7; s.store[int(Item::Ice)] = 2; s.split = true;
   State quote = s;
   const double paid = SellCommon(s, true);
   CHECK(paid > 0 && paid == SellCommon(quote, true));
   CHECK(std::abs(ore - 5.6) < 1e-8 && s.store[int(Item::Ice)] == 0);
   CHECK(SellCommon(s, false) > 0 && ore == 0);
 }
	{ // cheapest way to own every item if you start by buying: no chain of buy, craft, sell may profit
		std::array<double, NItems> c; for (int i = 0; i < NItems; i++) c[i] = Items[i].buyable ? Items[i].price * BuyMarkup : std::numeric_limits<double>::infinity();
		for (int k = 0; k < 20; k++) for (auto& r : Recipes) { double t = 0; for (auto q : r.in) if (q.n > 0) t += c[int(q.item)] * q.n; c[int(r.out)] = std::min(c[int(r.out)], t / r.n); }
		for (int i = 1; i < NItems; i++) if (c[i] <= Items[i].price) { fails++; printf("FAIL free money: %s made for %.0f sells for %.0f\n", Items[i].name, c[i], Items[i].price); }
	}
	for (auto& r : Recipes) { double t = 0; for (auto q : r.in) t += Items[int(q.item)].price * q.n; if (t >= Items[int(r.out)].price * r.n) { fails++; printf("FAIL %s loses value: %.0f in, %.0f out\n", Items[int(r.out)].name, t, Items[int(r.out)].price * r.n); } }
	{ // every playable unlock can be reached using only playable unlocks
		State s; bool go = true; while (go) { go = false; for (int i = 0; i < NUnlocks; i++) { auto& d = Unlocks[i]; if (!s.has[i] && Open(i) && (d.need1 < 0 || s.has[d.need1]) && (d.need2 < 0 || s.has[d.need2])) s.has[i] = go = true; } }
		for (int i = 0; i < NUnlocks; i++) if (Open(i) && !s.has[i]) { fails++; printf("FAIL unreachable: %s\n", Unlocks[i].name); } }
	{ // bootstrapping: from raw rock alone, with unlocks taken in order, everything must become possible without buying parts
		State s; std::array<bool, NItems> can{}; for (int i = 0; i < NRaw; i++) can[i] = true; bool go = true;
		while (go) { go = false; for (int i = 0; i < NUnlocks; i++) { auto& d = Unlocks[i]; if (!s.has[i] && Open(i) && (d.need1 < 0 || s.has[d.need1]) && (d.need2 < 0 || s.has[d.need2]) && (d.parts <= 0 || can[int(d.part)])) s.has[i] = go = true; }
			for (int r = 0; r < NRecipes; r++) { auto& R = Recipes[r]; auto& m = Machines[int(R.at)]; if (can[int(R.out)] || !Allowed(s, R.at) || !RecipeAllowed(s, r) || (m.frames && !can[int(Item::Frame)]) || (m.circuits && !can[int(Item::Circuit)]) || (m.motors && !can[int(Item::Motor)])) continue; bool ok = true; for (auto q : R.in) if (q.n > 0) ok &= can[int(q.item)]; if (ok) can[int(R.out)] = go = true; } }
		for (int i = 0; i < NItems; i++) if (!can[i]) { fails++; printf("FAIL cannot be made from scratch: %s\n", Items[i].name); } for (int i = 0; i < NUnlocks; i++) if (Open(i) && !s.has[i]) { fails++; printf("FAIL cannot be unlocked from scratch: %s\n", Unlocks[i].name); } }
	{ State s; s.cash = 0; s.fuel = 0; Refuel(s); CHECK(s.fuel >= 4); CHECK(Margin(s) > 0); s.hull = 0; Repair(s); CHECK(s.hull >= .6); s.cash = 1000; Rescue(s); CHECK(std::abs(s.cash - 850) < 1e-9); }
	{ State a; double m0 = Margin(a); a.hold[2] = 12; CHECK(Margin(a) < m0); CHECK(Accel(a) < Wren.accel); }
	{ // yard: retort turns ice to water; break the belt and it stops; heat and power throttle
		State s; s.store[1] = 10; Tick(s, 3.01); CHECK(s.store[int(Item::Water)] >= 1); CHECK(s.yard[3].rate == 1); Remove(s, 1); Tick(s, 1); CHECK(std::string(s.yard[2].why) == "Not joined to a hopper"); }
	{ State s; s.store[1] = 10; Remove(s, 4); Tick(s, .1); CHECK(s.yard[3].rate < .3); }
	{ State s; s.store[1] = 10; Remove(s, 5); Tick(s, .1); CHECK(s.yard[3].rate == 0); s.has[int(U::NightShift)] = true; Tick(s, .1); CHECK(s.yard[3].rate == .5); }
	{ // mass balance through one batch, and refund on removal
		State s; s.store[1] = 1.176; Tick(s, 1); CHECK(s.store[1] < 1e-9); double c = s.cash; Remove(s, 3); CHECK(std::abs(s.store[1] - 1.176) < 1e-9); CHECK(s.cash == c + Machines[int(M::Retort)].credits); }
	{ State s; CHECK(CanPlace(s, M::Conveyor, 2, 7, 0)); CHECK(CanPlace(s, M::Conveyor, -1, 0, 0)); CHECK(CanPlace(s, M::Smelter, 12, 2, 0)); CHECK(!CanPlace(s, M::Conveyor, 12, 2, 0)); }
	{ // step size must not change the outcome by much
		State a, b; a.store[1] = b.store[1] = 50; Tick(a, 60); for (int i = 0; i < 3600; i++) Tick(b, 1. / 60); CHECK(std::abs(a.store[int(Item::Water)] - b.store[int(Item::Water)]) <= 1.01); }
	{ // cracking: aiming at the reading after four soundings must beat aiming blind, in every class
		for (int r = 0; r < NRocks; r++) { int hit[2] = {}; for (int k = 0; k < 2; k++) { State s; for (int i = 0; i < 3000; i++) { s.know.fill(0); auto c = Begin(s, Rock(r)); if (k) Sound(s, c, nullptr, 4); s.toolHeat = 0; while (c.strain < c.est) { Heat(s, c, .02); s.toolHeat = 0; } if (Let(s, c) == Release::Clean) hit[k]++; } }
			printf("%-13s clean blind %2d%%  after 4 soundings %2d%%\n", Rocks[r].name, hit[0] / 30, hit[1] / 30); CHECK(hit[1] > hit[0] + 300 || hit[0] < 2700); CHECK(hit[1] > 1950); } }
	{ State s; for (int i = 0; i < 500; i++) { Site site{Rock(i % NRocks), 3, Grade(i % 3), 0, 0, 0, 9, 90, Item(5 + i % 8), .5}; auto a = Assay(s, site, 3, i % 2 ? Release::Clean : Release::Burst); double t = 0; for (double x : a) { CHECK(x >= 0); t += x; } CHECK(std::abs(t - 3) < 1e-9); } }
	{ State s, t; s.store[1] = 20; s.has[3] = true; s.know[2] = 5; Tick(s, 7.3); CHECK(LoadState(t, Save(s))); CHECK(Save(t) == Save(s)); CHECK(!LoadState(t, "junk")); CHECK(LoadState(t, Save(s) + "\n\n")); auto x = Save(s); CHECK(!LoadState(t, x.substr(0, x.size() / 2))); CHECK(!LoadState(t, "overburden 1\nm 99 0 0 0 0 0 0\nend\n")); Tick(s, 5); LoadState(t, x); Tick(t, 5); CHECK(Save(t) == Save(s)); }
	{ State s; s.store[1] = 100; double a = Sell(s, Item::Ice, 1), b; Sell(s, Item::Ice, 80); b = Sell(s, Item::Ice, 1); CHECK(b < a * .6); CHECK(s.lien < LienStart); }
	{ // splitting the pay: the crew takes its fifth after the lien, the yard runs a fifth faster, a tow is free, and an old save without it still loads
		State a, b; b.split = true; Earn(a, 1000); Earn(b, 1000); CHECK(a.lien == b.lien); CHECK(std::abs(a.cash - 6000 - 800) < 1e-9); CHECK(std::abs(b.cash - 6000 - 640) < 1e-9); CHECK(std::abs(b.shared - 160) < 1e-9); double c = b.cash; Rescue(b); CHECK(b.cash == c);
		State d, e; e.split = true; d.store[1] = e.store[1] = 200; Tick(d, 60); Tick(e, 60); CHECK(e.made[int(Item::Water)] > d.made[int(Item::Water)] * 1.1); std::string o = Save(e); State g; CHECK(LoadState(g, o) && g.split && g.shared == e.shared); auto q = o.find("\nq "), z = o.find('\n', q + 1); o.erase(q, z - q); CHECK(LoadState(g, o)); CHECK(!g.split); }
	{ // a burst destroys the finest material, a clean split keeps it
		State s; for (auto how : {Release::Clean, Release::Burst}) { Site t{Rock::Hollow, 3, Grade::Normal, 0, 0, 0, 9, 90, Item::Lonsdaleite, .3}; double got = 0; while (t.left > 0) got += Assay(s, t, 3, how)[int(Item::Lonsdaleite)]; CHECK(how == Release::Clean ? std::abs(got - .3) < 1e-6 : got == 0); } }
	{ // rarity must climb with depth, and nothing above its region may appear
		printf("veins per 1000 rocks   uncommon  rare  very rare  unique\n"); double last = -1; for (int z = 0; z < NZones; z++) { State s; int n[5] = {}, all = 0; for (int k = 0; k < 800; k++) { s.sites.clear(); s.wrecks.clear(); MakeField(s, z); for (size_t i = z == 0; i < s.sites.size(); i++) { all++; if (s.sites[i].left > 0) n[int(Items[int(s.sites[i].vein)].tier)]++; } } printf("%-22s %8d %5d %10d %7d\n", Zones[z].name, n[1] * 1000 / all, n[2] * 1000 / all, n[3] * 1000 / all, n[4] * 1000 / all); double hi = double(n[2] + n[3] + n[4]) / all; CHECK(hi > last); last = hi; if (z == 0) CHECK(n[3] + n[4] == 0); } }
	{ // layout matters: a wall on the threatened side takes strikes that would otherwise damage machines
		int hit[2] = {}; for (int w = 0; w < 2; w++) for (int k = 0; k < 400; k++) { State s; s.rng = 99 + k * 7; s.has[int(U::Bumpers)] = true; s.cash = 1e6; if (w) for (int y = 3; y < 12; y += 3) CHECK(Place(s, M::Wall, 0, y, 1)); s.threat = Threat::Stream; s.threatSize = 1; s.threatSide = 0; Strike(s); hit[w] += s.struck; } printf("strikes on machines: open %d, walled %d\n", hit[0], hit[1]); CHECK(hit[1] * 3 < hit[0]); }
	{ // trouble can never end a run: 3000 hours untended still leaves a yard that can be repaired
		State s; s.has[int(U::Smelting)] = true; Tick(s, 0); for (int i = 0; i < 6000; i++) Tick(s, .5); CHECK(s.yard.size() == 6); for (auto& m : s.yard) CHECK(m.health >= .1); CHECK(s.cash == 6000); s.cash = 1e5; for (int i = 0; i < 6; i++) if (s.yard[i].health < 1) CHECK(Mend(s, i)); }
	{ State s; s.has[int(U::Overdrive)] = true; s.store[1] = 50; Tick(s, .01); double u1 = s.use; CHECK(SetClock(s, 3, 2)); Tick(s, .01); CHECK(s.use > u1 + 20 * 1.3); }
	{ // charter: cannot advance early, opens the next region when paid
		State s; CHECK(!Advance(s)); for (int k = 0; k < 4; k++) { auto q = Phases[0].need[k]; s.store[int(q.item)] += q.n; if (q.n > 0) CHECK(Give(s, k, 1e9)); } size_t n = s.sites.size(); CHECK(Advance(s)); CHECK(s.phase == 1 && s.sites.size() == n + 15); CHECK(!Advance(s)); CHECK(Goals(s).size() > 5); }
	{ // outposts: need soundings, produce, lose to trouble less when shielded, survive a save
		State s; s.has[int(U::Outposts)] = true; s.cash = 1e6; s.store[int(Item::Frame)] = 9; s.store[int(Item::Motor)] = 3; s.store[int(Item::Steel)] = 20; CHECK(!Settle(s, 1)); s.sites[1].heard = 4; CHECK(Settle(s, 1)); CHECK(Shield(s, 0)); Tick(s, 40); CHECK(s.outposts[0].stored > 1); State t; CHECK(LoadState(t, Save(s))); CHECK(t.outposts.size() == 1 && t.sites[1].outpost); CHECK(Collect(t, 0) > 1); CHECK(Load(t) <= HoldCap(t) + 1e-9); }
	{ State s; int w = 0; CHECK(Salvage(s, w, true)); CHECK(!Salvage(s, w, true)); int n = 0; for (bool d : s.drawings) n += d; CHECK(n == 1); }
	{ // the Awning: every sail can be made, needs grow, the world answers the first sale and never goes backwards, old saves still load
		State s; s.phase = 1; double last = 0, seen = 0; auto a = Impact_(s); CHECK(a.traffic == 0 && a.city == 0); s.store[1] = 1; Sell(s, Item::Ice, 1); CHECK(Impact_(s).traffic >= 1 && Impact_(s).city > 0); s.store.fill(1000); CHECK(!LaunchSail(s));
		for (int k = 0; k < NSails; k++) { double r = SailReward(k); CHECK(r > last * .62); last = r; CHECK(GiveSail(s, 0, .5)); auto b = Impact_(s); CHECK(b.section > seen); seen = b.section; for (int j = 0; j < 4; j++) GiveSail(s, j, 1e9); CHECK(!GiveSail(s, 0, 1)); State t; CHECK(LoadState(t, Save(s)) && Save(t) == Save(s)); CHECK(LaunchSail(s)); }
		CHECK(s.sails == NSails && !SailReady(s) && !GiveSail(s, 0, 1)); auto e = Impact_(s); CHECK(std::abs(e.section - 1) < 1e-9 && e.warming < .21); double all = 0; for (int k = 0; k < NSails; k++) all += SailReward(k); printf("lead sails pay %.0f first, %.0f last, %.1f million in all\n", SailReward(0), last, all / 1e6);
		State q; auto x = Save(q); size_t p = x.find("\na "); x.erase(p, x.find('\n', p + 1) - p); CHECK(LoadState(q, x)); }
	{ // letting up: free before the marks, costs strain inside them, and tapping your way up without sounding never beats sounding first
		State s; auto c = Begin(s, Rock::Rubble); c.strain = .02; CHECK(Let(s, c) == Release::Nothing && c.strain == .02 && c.last < 0); int slips = 0, n = 0; for (int i = 0; i < 400; i++) { auto k = Begin(s, Rock::Rubble); Sound(s, k); double a, b; Window(k, a, b); CHECK(a <= (k.lo + k.hi) / 2 + 1e-9 && b >= (k.lo + k.hi) / 2 - 1e-9); if (a + .001 < k.lo) { n++; k.strain = k.lo - .0005; if (k.strain > a) { slips++; CHECK(Let(s, k) == Release::Slip); CHECK(k.strain < k.lo * .51); } } } CHECK(slips > 20);
		double t[2] = {}, got[2] = {}; for (int tap = 0; tap < 2; tap++) for (int i = 0; i < 2000; i++) { State q; q.rng = 99 + i * 7; auto k = Begin(q, Rock::Rubble); if (!tap) Sound(q, k, nullptr, 4), t[0] += 6; for (int j = 0; j < 60; j++) { double go = tap ? k.est - k.err + j * .03 : k.est; while (k.strain < go) { Heat(q, k, .05); q.toolHeat = 0; t[tap] += .05; } auto r = Let(q, k); t[tap] += 1; if (r == Release::Clean) got[tap]++; if (r >= Release::Clean) break; } } printf("clean splits a minute: sounding %.2f, tapping blind %.2f\n", got[0] / t[0] * 60, got[1] / t[1] * 60); CHECK(got[0] / t[0] > got[1] / t[1] * 1.05); }
	{ State s; s.lien = 10; double c = s.cash; Earn(s, 1000); CHECK(s.lien == 0 && s.cash == c + 990); }
	{ // Gunnel's marked rocks: there from the day a region opens, added to a save that never had them, never swapped for another rock, never settled
		State s; CHECK(Marked(s, 6) < 0); for (int z = 1; z < NZones; z++) MakeField(s, z); for (int n : {6, 11, 14}) CHECK(Marked(s, n) >= 0); std::string o = Save(s), old; std::istringstream in(o); for (std::string l; std::getline(in, l);) if (l.rfind("s ", 0) == 0) { const auto k = l.rfind(' '); if (l.substr(k) == " 0") old += l.substr(0, k) + "\n"; } else old += l + "\n";
		State t; CHECK(LoadState(t, old)); CHECK(t.sites.size() == s.sites.size()); for (int n : {6, 11, 14}) CHECK(Marked(t, n) >= 0); CHECK(LoadState(t, o) && Save(t) == o); s.sites[Marked(s, 6)].tonnes = 0; Refresh(s); CHECK(Marked(s, 6) >= 0); s.has[int(U::Outposts)] = true; s.sites[Marked(s, 14)].heard = 4; CHECK(!Settle(s, Marked(s, 14))); CHECK(Called(s.sites[Marked(s, 14)]) == "Number 14"); }
	{ // the guide: it always has something to say, and doing what it says finishes every phase
		State s; for (auto& x : s.store) x = 0; int steps = 0; std::string was; while (s.phase < NPhases && steps++ < 4000) { const std::string l = Lead(s); CHECK(!l.empty()); if (l != was && steps < 60) printf("  %s\n", l.c_str()); was = l; s.cash = 1e6; bool did = false;
				if (l.find("Hand over") != l.npos || l.find("Everything is in") != l.npos) { for (int k = 0; k < 4; k++) Give(s, k, 1e9); Advance(s); did = true; }
				if (!did) for (int i = 0; i < NUnlocks; i++) if (!s.has[i]) { std::string n = Unlocks[i].name; n[0] = char(std::tolower(n[0])); if (l.find("it " + n + " in the workshop") != l.npos) { s.know.fill(9999); s.store[int(Unlocks[i].part)] += Unlocks[i].parts; if (Unlock(s, U(i))) { did = true; break; } } }
				if (!did && l.find("on the deck, touching") != l.npos) for (int m = 0; m < NMachines && !did; m++) { std::string n = Machines[m].name; n[0] = char(std::tolower(n[0])); if (l.find("uild a " + n) == l.npos && l.find("uild an " + n) == l.npos) continue; s.store[int(Item::Frame)] += Machines[m].frames; s.store[int(Item::Circuit)] += 9; s.store[int(Item::Motor)] += 9; for (int x = 0; x < YardW && !did; x++) for (int y = 0; y < YardH && !did; y++) if (Joins(s, M(m), x, y, 0)) did = Place(s, M(m), x, y, 0); if (!did) for (int x = 0; x < YardW && !did; x++) for (int y = 0; y < YardH && !did; y++) did = Place(s, M(m), x, y, 0); for (int k = 0; k < 9; k++) for (M e : {M::Solar, M::Radiator}) { bool put = false; for (int x = YardW - 1; x >= 0 && !put; x--) for (int y = YardH - 1; y >= 0 && !put; y--) put = Place(s, e, x, y, 0); } }
				if (!did && l.find("to make") != l.npos) for (int m = 0; m < int(s.yard.size()) && !did; m++) for (int r = 0; r < FirstAlt && !did; r++) { std::string a = Machines[int(s.yard[m].type)].name, b = Items[int(Recipes[r].out)].name; a[0] = char(std::tolower(a[0])); b[0] = char(std::tolower(b[0])); if (l.find("ell the " + a + " to make " + b + ".") != l.npos) did = SetRecipe(s, m, r); }
				if (!did) for (auto q : Phases[s.phase].need) if (q.n > 0) { std::string b = Items[int(q.item)].name; b[0] = char(std::tolower(b[0])); if (l.rfind("For the " + b + ":", 0) == 0 || l.rfind("The yard is making " + b, 0) == 0) { s.store[int(q.item)] += q.n; did = true; break; } }
				if (!did) { printf("stuck: %s\n", l.c_str()); CHECK(false); break; } } CHECK(s.phase == NPhases); s.phase = 1; CHECK(!Lead(s, true).empty()); printf("  %s\n", Lead(s, true).c_str()); }
	{ // letting go where the marks say always gets there: a slip moves the marks up, so nobody can be stuck on one rock
		State s; int worst = 0, burst = 0; for (int k = 0; k < 6000; k++) { Crack c = Begin(s, Rock(k % NRocks), 0); Sound(s, c, nullptr, 3); int n = 0; for (; n < 40; n++) { c.strain = std::max(c.strain, c.est - .03); const Release r = Let(s, c); if (r == Release::Clean) break; if (r == Release::Burst) { burst++; break; } } worst = std::max(worst, n); }
		printf("  slips before a split, worst %d; bursts %.1f%%\n", worst, burst / 60.); CHECK(worst < 6 && burst < 600); }
	{ // the Heron: owned before flown, swapped only when empty, saved and loaded, old saves fly the Wren, never stranded at the dock
		State s; CHECK(!Swap(s, 1)); CHECK(HoldCap(s) == 12); s.has[int(U::Heron)] = true; s.hold[1] = 1; CHECK(!Swap(s, 1)); s.hold[1] = 0; s.fuel = 3; CHECK(Swap(s, 1)); CHECK(std::abs(s.fuel - 9) < 1e-9 && HoldCap(s) == 36); const std::string o = Save(s); State t; CHECK(LoadState(t, o) && t.ship == 1 && Save(t) == o); std::string old = o; const size_t p = old.find("\nh "); old.erase(p, old.find('\n', p + 1) - p); State v; CHECK(LoadState(v, old) && v.ship == 0); CHECK(!LoadState(v, std::string(o).replace(o.find("\nh 1"), 4, "\nh 7")));
		s.fuel = TankCap(s); Burn(s, 275); s.hold[2] = 36; CHECK(s.fuel > BurnFuel(s, 275)); s.hold[2] = 0; CHECK(Swap(s, 0) && s.ship == 0 && s.fuel <= TankCap(s)); }
	{ // two arms: both in the marks is a slab, one is a piece, either past them is a burst; watching both needles beats ignoring the second
		State s; s.ship = 1; auto mk = [&](double a, double b) { auto c = Begin(s, Rock::Rubble); Sound(s, c, nullptr, 5); CHECK(c.twin && c.pace > 1.3); const double m = (c.lo + c.hi) / 2; c.strain = a < 0 ? c.lo * .3 : a > 1 ? c.hi + .05 : m; c.strain2 = b < 0 ? c.lo * .3 : b > 1 ? c.hi + .05 : m; const Release r = Let(s, c); return std::pair<Release, bool>(r, c.slab); };
		CHECK(mk(.5, .5) == std::make_pair(Release::Clean, true)); CHECK(mk(.5, -1) == std::make_pair(Release::Clean, false)); CHECK(mk(-1, .5) == std::make_pair(Release::Clean, false)); CHECK(mk(.5, 2).first == Release::Burst); s.toolHeat = 0; CHECK(mk(2, .5).first == Release::Burst && s.toolHeat == 1); CHECK(mk(-1, -1).first == Release::Nothing);
		int slabs[3] = {}, bursts[3] = {}; for (int way = 0; way < 3; way++) for (int i = 0; i < 600; i++) { State q; q.ship = 1; q.rng = 5 + i * 13; auto c = Begin(q, Rock(i % NRocks)); Sound(q, c, nullptr, 4); for (int k = 0; k < 4000 && c.strain < c.est - .01; k++) { q.toolHeat = 0; c.rest = way == 0 ? c.strain2 > c.strain + .02 : way == 1; Heat(q, c, .02); } const auto r = Let(q, c); slabs[way] += r == Release::Clean && c.slab; bursts[way] += r == Release::Burst; }
		printf("  Heron, of 600: watching both %d slabs %d bursts; second arm resting %d slabs %d bursts; ignoring it %d slabs %d bursts\n", slabs[0], bursts[0], slabs[1], bursts[1], slabs[2], bursts[2]); CHECK(slabs[0] > 400); CHECK(slabs[1] == 0 && bursts[1] < 120); CHECK(bursts[2] > 300); }
	fails += Late(); fails += Forward(); fails += Living();
	printf(fails ? "%d failed\n" : "all rules tests pass\n", fails); return fails > 0;
}
