#pragma once
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <map>
#include <vector>
#include "../Game/Source/Overburden/Rules/Goals.h"
namespace ob::ahead { std::string Title(U); }
namespace factorytest {
using namespace ob;
struct Style { const char* name; double aim; int soundings; bool factory, mine; bool defend; int hull = 2, water = 1; std::array<int, NBenches> way{}; bool rigs = true; };  // rigs: leaves them on rocks it has sounded, empties them on the way home and moves them on. way: what it mounts on each bench, 0 leaves it empty. hull: the first specialist it buys. water: who gets it
// what the bots may buy: everything finished in the rules, even where the game still waits for a model or a page. The Albatross and the Roc have no rule yet, so nobody buys them here.
static bool Open(int i) { const U x = U(i); return Unlocks[i].playable || x == U::Specialist || x == U::Auk || x == U::Tern || x == U::Pelican || x == U::Works; }
static bool verbose = false;
struct Bot {

	Style st; State s;
 // Nonzero only for the ordered campaign. Run material trips under the
 // same rules, leaving the actual story transitions to the pilot.
 int orderJob = 0;
 int milestone = 2;
 void beaconPay() {
  if (orderJob != 8) return;
  while (milestone < 8) {
   if (milestone == 2 && s.slip.tonnes < 4) break;
   if (milestone == 3 && s.supplied <= 1) break;
   if (milestone == 4 && !Has(s,U::TrimSaw)) break;
   if (milestone == 5 && !Has(s,U::Smelting)) break;
   if (milestone == 6 && s.made[int(Item::Steel)] == 0) break;
   // Job 7 requires the story impact, outside this benchmark.
   if (milestone == 7) break;
   Earn(s,StarterPay[milestone++]);
  }
 }
 bool stranded = false;
 bool charter() const { return orderJob == 8 || orderJob == 14 || orderJob == 17 || orderJob == 20; }
 bool finished() {
  if (charter()) return PhaseReady(s);
  if (orderJob == 12) return SailReady(s);
  if (orderJob == 13) return count(M::Watch) || count(M::Decoy);
  return orderJob == 16 && Has(s,U::Outposts) && s.cash >= RigCost + 5000 &&
    s.store[int(Item::Frame)] >= 3 && s.store[int(Item::Motor)] >= 1;
 }
  double t = 0, last = 0, gap = 0, gapAt = 0, lien = -1, phase[5] = {}; int firsts = 0, sorties = 0; double earned = 0, bought = 0, fuelPaid = 0, all = -1; std::map<std::string, bool> seen{}; std::array<double, NItems> spent{}, need{}, direct{}; double block[4] = {}, at45 = 0; int first45 = 0, stages = 0; double worksDone = -1, hullAt = -1, worksAt = -1; int fixed = -1, trips[NShips] = {}, wedged = 0, blocks = 0, wedgeBursts = 0; double tons[NShips] = {}, worth[NShips] = {}, fuel[NShips] = {}, hrs[NShips] = {};
	// what a person would notice, on its own clock so that the bot plays the same with or without it: firsts, deeds, a rank learned, a sail sent
	double felt = 0, dull[4] = {}; std::vector<double> waits[4]; int nDeeds = 0, nRanks = 0, sailsWas = 0, looks = 0, three = 0, more = 0; std::string nearWas, midWas, farWas; int swaps[3] = {}, kinds[3][5] = {}; std::array<int, NRocks> rankWas{}; std::array<bool, NDeeds> deedWas{};
	void feel(const std::string& n) { static const double from[] = {0, 10, 60, 120}, to[] = {10, 60, 120, 1e9}; const double w = t - felt; for (int k = 0; k < 4; k++) if (t >= from[k] && t < to[k]) { dull[k] = std::max(dull[k], w); if (w > 1e-6) waits[k].push_back(w); } felt = t; if (verbose) printf("  %6.1f h      %s\n", t, n.c_str()); }
	// the strict clock: only something to do, find, choose, or see built. No ranks, no counts reached, no sail like the last one
	double fresh = 0; std::vector<std::pair<double, double>> calm; int newOnes = 0; double early[2] = {-1, -1};  // calm: when a wait ended and how long it was. early: the first two new things between minutes 24 and 42
	void real(const std::string& n) { calm.push_back({t, t - fresh}); fresh = t; newOnes++; if (t >= .4 && t <= .7) { if (early[0] < 0) early[0] = t; else if (early[1] < 0) early[1] = t; } if (verbose) printf("  %6.1f h    + %s\n", t, n.c_str()); }
	// the finds, the callers and the builds, answered without much thought: some people keep things and some do not
	std::array<uint8_t, MaxLife> lifeWas{}; std::map<std::string, double> when{}; int jobWas = 0, jobHouse = -1, lapses = 0; std::string jobName; int vow = -1; bool vowCrew = false; int vows[2] = {}, kept[2] = {}; double said = 0; int bent = 0, held = 0, told = 0; std::array<double, NItems> claim{}; double rigs = 0, rigTons = 0, rigWorth = 0; int moved = 0; std::map<int, double> bore{};  // rigs: summed over the launches
	bool saving() const { return !s.has[size_t(U::Heron)]; }  // the first ship comes before curtains
	int leaning(int i) const { return 1 + int((uint32_t(i) * 7919u + uint32_t(bent)) >> 3 & 1u); }
	void life() {
		for (LifeSort k : {LifeSort::Find, LifeSort::Ask}) if (const int i = Waiting(s, k); i >= 0) { real(std::string(k == LifeSort::Find ? "find: " : "caller: ") + Life[i].name); Pick(s, i, leaning(i)); } Deliver(s);
		for (const bool door : {false, true}) if (const Extra& a = door ? s.caller : s.found_; a.state == 1) { real((door ? "caller: " : "find: ") + Spell(s, a).name); Answer(s, door, a.sort == Sort_::Mark ? (st.aim > .1 ? 2 : 1) : 1 + int((a.seed * 7919u) >> 3 & 1u)); }
		if (jobWas && s.caller.state != jobWas) { const auto& n = s.news; bool lapsed = false; for (size_t k = n.size() > 6 ? n.size() - 6 : 0; k < n.size(); k++) lapsed |= n[k].hours >= t * 60 - 40 && ((jobHouse >= 0 && n[k].text.find(Houses[jobHouse].name + 1) == 1 && n[k].text.find("has bought elsewhere") != std::string::npos) || (jobHouse < 0 && n[k].text.find("has lapsed") != std::string::npos)); lapses += lapsed; if (verbose && lapsed) printf("  %6.1f h      lapsed: %s\n", t, jobName.c_str()); if (!lapsed) real("settled: " + jobName); } jobWas = s.caller.state > 1 ? s.caller.state : 0; if (jobWas) { jobName = Spell(s, s.caller).name; jobHouse = s.caller.sort == Sort_::Order ? s.caller.house : -1; }
		if (!saving()) { bool set = false; for (int turn = 0; turn < 2 && !set; turn++) for (int i : Offers(s)) if (!set) set = Pick(s, i, turn ? 3 - leaning(i) : leaning(i)); }
		for (int i = 0; i < NLife; i++) { if (s.life[i] >= 4 && lifeWas[i] < 4 && Life[i].sort != LifeSort::Find) real(std::string(Life[i].sort == LifeSort::Ask ? "settled: " : "built: ") + Life[i].ways[s.life[i] - 4].name); lifeWas[i] = s.life[i]; }
	}
	double aside(Item i) const { double n = 0; if (Job j; Working(s, j) && j.task == LifeTask::Bring && j.what == int(i)) n += j.want - j.have; if (!saving()) { double most = 0; for (int o : Offers(s)) { const auto& l = Life[o].ways[leaning(o) - 1]; if (l.what == int(i)) most = std::max(most, l.n); if (Stored(s) > StoreCap(s) * .55) break; } n += most; } if (!st.factory) for (int k = 0; k < NUnlocks; k++) if (Unlocks[k].part == i && shops(k) && !s.has[k] && Open(k) && (Unlocks[k].need1 < 0 || s.has[Unlocks[k].need1]) && (Unlocks[k].need2 < 0 || s.has[Unlocks[k].need2]) && s.cash > Unlocks[k].credits * .7) { n += Unlocks[k].parts; break; } return n; }  // ore kept out of the sale for somebody who asked, and for the next build
	void look() {  // at the dock, before the next launch
		if (Stored(s) > StoreCap(s) + 1) printf("  FAIL %.1f h: %.0f t in a store for %.0f\n", t, Stored(s), StoreCap(s));
		for (int i = 0; i < NDeeds; i++) if (s.deeds[i] && !deedWas[i]) { deedWas[i] = true; nDeeds++; feel(std::string("deed: ") + Deeds[i].name); } for (int i = 0; i < NRocks; i++) if (const int k = Rank(s, Rock(i)); k > rankWas[i]) { rankWas[i] = k; nRanks++; feel(std::string("rank ") + std::to_string(k) + " in " + Rocks[i].name); } if (s.sails > sailsWas) { sailsWas = s.sails; feel("lead sail " + std::to_string(s.sails)); }
		for (int b = 0; b < NBenches; b++) if (st.way[b] && !s.way[b] && Mount(s, b, st.way[b])) feel(std::string("mounted ") + Benches[b].way[st.way[b] - 1].name);
		if (sorties < 1) return; const auto a = Ahead(s); looks++; const bool ok = !a.near.name.empty() && !a.middle.name.empty() && !a.far.name.empty() && a.near.kind != a.middle.kind && a.near.kind != a.far.kind && a.middle.kind != a.far.kind; three += ok; if (a.near.name != nearWas) { nearWas = a.near.name; swaps[0]++; } if (a.middle.name != midWas) { midWas = a.middle.name; swaps[1]++; } if (a.far.name != farWas) { farWas = a.far.name; swaps[2]++; if (verbose) printf("           far now: %s\n", farWas.c_str()); } kinds[0][int(a.near.kind)]++; kinds[1][int(a.middle.kind)]++; kinds[2][int(a.far.kind)]++; if (!ok && verbose) printf("  not three kinds: %s / %s / %s\n", a.near.name.c_str(), a.middle.name.c_str(), a.far.name.c_str());
		const auto line = OneMore(s); more += !line.empty(); if (verbose) printf("  %6.1f h  ? %s\n", t, line.c_str()); if (verbose) { printf("  %6.1f h  # clean %d of %d finds %d calm %.0f rock %d quest %d zone %d cash %.0f store %.0f/%.0f hold %.0f ship %d crew %d", t, s.clean, s.cracks, Turned(s, LifeSort::Find), s.hours - s.calmAt, s.attempt.named, quest, s.phase, s.cash, Stored(s), StoreCap(s), HoldCap(s), s.ship, s.crew.row); for (const auto& o : s.outposts) printf(" {rig %.0f t left, %.1f held, health %.2f}", s.sites[size_t(o.site)].tonnes, o.stored, o.health); for (int i : Offers(s)) printf(" | %s: %s %.1f/%.0f or %s %.1f/%.0f", Life[i].name, Items[Life[i].ways[0].what].name, s.store[Life[i].ways[0].what], Life[i].ways[0].n, Items[Life[i].ways[1].what].name, s.store[Life[i].ways[1].what], Life[i].ways[1].n); printf("\n"); } claim.fill(0); if (line.find("fills the order, with") != std::string::npos) for (const auto& q : s.board) if (line.find(Items[int(q.item)].name + 1) != std::string::npos) claim[int(q.item)] = q.n;
		said = 0; if (const size_t at = line.find("with "); at != std::string::npos) said = std::atof(line.c_str() + at + 5);
		vow = -1; vowCrew = line.find("The crew will be done") != std::string::npos; if (line.find("One more load buys") == 0 || line.find("One more load pays for") == 0) for (int i = 0; i < NUnlocks; i++) if (!s.has[size_t(i)] && line.find(" " + ob::ahead::Title(U(i))) != std::string::npos) vow = i;
		if (line.find("crew can start") != std::string::npos) for (int i : Offers(s)) for (const auto& q : Life[i].ways) if (line.find(q.name) != std::string::npos) claim[q.what] = q.n; if (line.find("settles it, with") != std::string::npos) if (double have, w; Asked(s, have, w) && Life[s.ask.row].ways[s.life[size_t(s.ask.row)] - 2].task == LifeTask::Bring) claim[Life[s.ask.row].ways[s.life[size_t(s.ask.row)] - 2].what] = w - have; if (verbose && sorties % 25 == 1) printf("           near %s (%s, %.1f loads); middle %s (%s, %.1f); far %s (%s, %.0f). %s\n", a.near.name.c_str(), a.near.left.c_str(), a.near.loads, a.middle.name.c_str(), a.middle.left.c_str(), a.middle.loads, a.far.name.c_str(), a.far.left.c_str(), a.far.loads, line.c_str());
	}
	void first(const std::string& n) { if (seen[n]) return; when[n] = t; seen[n] = true; firsts++; feel(n); real(n); if (t - last > gap) { gap = t - last; gapAt = last; } Gap(t); if (t <= 45) first45 = firsts; last = t; }
	void Gap(double now) { for (int k = 0; k < 4; k++) { static const double from[] = {0, 60, 120, 200}, to[] = {60, 120, 200, 1e9}; if (last >= from[k] && last < to[k]) block[k] = std::max(block[k], now - last); } }  // the longest wait that began in each stretch
	bool late() const { return orderJob || s.phase >= 2; }  // from here the bot plans; before it, it plays exactly as it always did
	// everything asked for, worked back through the recipes to raw rock, less what is in store
	void plan() {
		need.fill(0); for (int k = 0; k < NUnlocks; k++) { auto& d = Unlocks[k]; if (!s.has[k] && Open(k) && (d.need1 < 0 || s.has[d.need1]) && (d.need2 < 0 || s.has[d.need2])) need[int(d.part)] = std::max(need[int(d.part)], d.parts); }
		if (s.phase < NPhases) for (int k = 0; k < 4; k++) need[int(Phases[s.phase].need[k].item)] += Phases[s.phase].need[k].n - s.given[k];
		if (!orderJob) for (auto& c : s.board) need[int(c.item)] += c.n;
		int busy = 0; for (int w : order()) if (Has(s, U::Works) && s.works[w].stage < NStages && busy++ < 2) for (int k = 0; k < 4; k++) { auto q = Works_[w].stages[s.works[w].stage].need[k]; if (q.n > 0) need[int(q.item)] += q.n - s.works[w].given[k]; }
		direct = need; for (Item i : {Item::Alloy, Item::Motor, Item::Circuit, Item::Magnet, Item::Pgm}) { const double k = spare(i); need[int(i)] += k; direct[int(i)] += k; } if (s.sails < NSails) for (int k = 0; k < 4; k++) { auto q = SailNeed(s.sails)[k]; if (q.n > 0) need[int(q.item)] += q.n - s.sailGiven[k]; }
		for (M m : {M::Assembly, M::Separator, M::Hangar, M::MassDriver, M::Reactor}) if (Allowed(s, m) && !count(m)) { auto& d = Machines[int(m)]; need[int(Item::Frame)] += d.frames; need[int(Item::Circuit)] += d.circuits; need[int(Item::Motor)] += d.motors; }
		need[int(Item::Frame)] += 6; need[int(Item::Circuit)] += 6; need[int(Item::Motor)] += 3; need[int(Item::Propellant)] += 10;
		std::array<double, NItems> add = need; for (int i = NItems - 1; i >= int(Item::Water); i--) for (int pass = 0; pass < 1; pass++) { double lack = add[i] - s.store[i]; if (lack <= 0) continue; for (int r = 0; r < FirstAlt; r++) if (int(Recipes[r].out) == i) { for (auto q : Recipes[r].in) if (q.n > 0) { add[int(q.item)] += lack / Recipes[r].n * q.n; } break; } }
		need = add; s.keep[int(Item::Propellant)] = direct[int(Item::Propellant)];  // told to hold what a barge is waiting for, or the tank would drink it
	}
	std::array<int, 5> order() { std::array<int, 5> o{1, 0, 4, 2, 3}; std::stable_sort(o.begin(), o.end(), [&](int a, int b) { return s.works[a].stage < s.works[b].stage; }); return o; }
	double spare(Item i) { return i == Item::Alloy && Has(s, U::Assembling) ? 2.4 : i == Item::Motor || i == Item::Circuit ? 3 : i == Item::Magnet && direct[int(Item::Core)] > 0 ? 1.2 : i == Item::Pgm && direct[int(Item::Core)] > 0 ? .16 : 0; }  // kept back for the next core or cutter
	double reserve(Item i) { double n = spare(i); for (int k = 0; k < NUnlocks; k++) { auto& d = Unlocks[k]; if (!s.has[k] && Open(k) && d.part == i && (d.need1 < 0 || s.has[d.need1]) && (d.need2 < 0 || s.has[d.need2]) && s.cash > d.credits * .6) n = std::max(n, d.parts); } return n; }  // parts held back from deliveries for a fitting it can nearly afford
	double lack(Item i) { return std::max(0., need[int(i)] - s.store[int(i)]); }
	void pass(double sec) { sec *= 1.5;  /* people are slower than bots */ while (sec > 0) { double d = std::min(sec, 60.); Tick(s, d * HoursPerSecond); t += d / 3600; sec -= d; } }
	bool touches(M m, int x, int y, int turn, bool carry, int distance) { Machine n{m, x, y, turn}; int w, h; Size(n, w, h); for (auto& o : s.yard) { if (carry && o.type != M::Conveyor && o.type != M::Hopper && o.type != M::Silo) continue; if (!carry && std::strcmp(o.why, "Running hot: add radiators")) continue; int ow, oh; Size(o, ow, oh); int dx = std::max({x - (o.x + ow), o.x - (x + w), 0}), dy = std::max({y - (o.y + oh), o.y - (y + h), 0}); if (distance ? std::max(dx, dy) <= distance : dx + dy == 0 && (std::min(x + w, o.x + ow) > std::max(x, o.x) || std::min(y + h, o.y + oh) > std::max(y, o.y))) return true; } return false; }
	bool put(M m) {
		auto& d = Machines[int(m)]; bool join = d.power < 0 || m == M::Silo || m == M::Conveyor; if (s.cash < d.credits || s.store[int(Item::Frame)] < d.frames || s.store[int(Item::Circuit)] < d.circuits || s.store[int(Item::Motor)] < d.motors) return false;
		for (int k = 0; k < 14; k++) {
            // Prefer a productive edge on the existing belt before extending it.
            int bx = -1, by = 0, bt = 0, bestLink = -100;
            for (int turn = 0; turn < 2; turn++) for (int x = 0; x < YardW; x++) for (int y = 0; y < YardH; y++) { int hh = turn ? d.w : d.h; if (m != M::Conveyor && y <= 7 && y + hh > 7) continue; if (CanPlace(s, m, x, y, turn)) continue; if (join && !touches(m, x, y, turn, true, 0)) continue; if (m == M::Radiator && !touches(m, x, y, turn, false, 2)) continue; if (!join && m != M::Radiator && m != M::Wall && y > 1 && y < YardH - 2) continue; if (m < M::Retort || m > M::Assembly || m == M::Fabricator) return Place(s,m,x,y,turn);
                const auto v = PreviewPlace(s,m,x,y,turn);
                if (!v.joins) continue;
                const int score = 20*v.heatLink + 12*v.waterLink + 15*v.slagLink - 10*v.dustPenalty;
                if (score > bestLink) { bx=x; by=y; bt=turn; bestLink=score; }
            }
            if (bx >= 0) return Place(s,m,bx,by,bt);
			if (!join) return false; int ex = 0; for (auto& o : s.yard) if (o.type == M::Conveyor && o.y == 7) ex = std::max(ex, o.x); if (!Place(s, M::Conveyor, ex + 1, 7, 0)) { bool ok = false; for (int y : {8, 6, 9, 5, 10, 4, 11, 3}) for (int x = 0; x < YardW && !ok; x++) if (!CanPlace(s, M::Conveyor, x, y, 0) && touches(M::Conveyor, x, y, 0, true, 0)) ok = Place(s, M::Conveyor, x, y, 0); if (!ok) return false; } }
		return false; }
	int count(M m) { int n = 0; for (auto& o : s.yard) n += o.type == m; return n; }
	double want(Item i) { if (late()) return need[int(i)]; double w = 0; for (int k = 0; k < NUnlocks; k++) { auto& d = Unlocks[k]; if (!s.has[k] && Open(k) && d.part == i && (d.need1 < 0 || s.has[d.need1]) && (d.need2 < 0 || s.has[d.need2])) w = std::max(w, d.parts); } if (s.phase < NPhases) for (int k = 0; k < 4; k++) if (Phases[s.phase].need[k].item == i) w += Phases[s.phase].need[k].n - s.given[k]; for (auto& c : s.board) if (c.item == i) w += c.n; if (i == Item::Frame || i == Item::Circuit) w += 8; if (i == Item::Motor) w += 4; return w; }
	void dock() {
		for (int i = 1; i < NRaw; i++) { tons[s.ship] += s.hold[i]; worth[s.ship] += s.hold[i] * Items[i].price; } const auto landed = s.hold; if (vowCrew) { vows[1]++; kept[1] += s.crew.row >= 0 && s.hours >= s.crew.until; } Dock(s); if (vow >= 0) { State q = s; const auto& d = Unlocks[vow]; for (int i = 1; i < NRaw; i++) Sell(q, Item(i), i == int(d.part) ? q.store[i] - d.parts : landed[i]); const double miss = std::ceil(std::max(0., d.parts - q.store[int(d.part)] - 1e-6)); vows[0]++; kept[0] += q.cash >= d.credits + (Items[int(d.part)].buyable ? miss * Items[int(d.part)].price * BuyMarkup : miss > 0 ? 1e18 : 0); } for (int i = 0; i < NItems; i++) if (claim[i] > 0 && i < NRaw && landed[i] >= said) { if (verbose && s.store[i] + 1e-6 < claim[i]) printf("           wrong: %s %.1f of %.1f\n", Items[i].name, s.store[i], claim[i]); told++; held += s.store[i] + 1e-6 >= claim[i]; } claim.fill(0); if (s.fuel < TankCap(s) - .5) { fuel[s.ship] += TankCap(s) - s.fuel; const double was = s.cash; if (orderJob) PaidRefuel(s); else Refuel(s); fuelPaid += was - s.cash; } if (s.hull < .8 && (!orderJob || s.cash >= (1 - s.hull) * 4000)) Repair(s); pass(45);
		for (int i = 0; i < NRaw; i++) if (s.found[i] && Items[i].tier > Tier::Common) first(std::string("found ") + Items[i].name);
		for (int i = int(s.board.size()) - 1; i >= 0; i--) if (!orderJob && Fill(s, i)) first("first contract"); if (orderJob == 12) for (int k = 0; k < 4; ++k) GiveSail(s,k,1e9);
  beaconPay();
  if (orderJob == 8 && !Has(s,U::Fabrication)) Unlock(s,U::Fabrication);
  if (!orderJob || charter()) for (int k = 0; k < 4; k++) if (s.phase < NPhases) { auto q = Phases[s.phase].need[k]; Give(s, k, !orderJob && late() && st.factory ? s.store[int(q.item)] - reserve(q.item) : 1e9); } if (!orderJob && Advance(s)) { phase[s.phase] = t; first(std::string("charter ") + Phases[s.phase - 1].name); }
		for (int i = 0; i < NUnlocks; i++) if (Open(i) && (st.factory || Unlocks[i].branch == Branch::Ship)) {
			if (orderJob) {
    const U u = U(i);
    if (orderJob == 8 && (u != U::TrimSaw && u != U::Smelting && u != U::Fabrication && u != U::GlassWorks)) continue;
    if (orderJob == 8 && u == U::Smelting && s.store[int(Item::IronOre)] < FirstIron) continue;
    if (u != U::TrimSaw && u != U::CatchNet && u != U::Smelting && u != U::Storage &&
        u != U::GlassWorks && u != U::Fabrication && u != U::Heron &&
        !(orderJob >= 12 && (u == U::Polymers || u == U::Electrolysis)) &&
        !(orderJob >= 13 && (u == U::WatchPost || u == U::Netting)) &&
        !(orderJob >= 14 && (u == U::Sintering || u == U::Assembling)) &&
        !(orderJob >= 16 && u == U::Outposts) && !(orderJob == 20 && u == U::Separation)) continue;
   }
   const int hull = i == int(U::Auk) ? 2 : i == int(U::Tern) ? 3 : i == int(U::Pelican) ? 4 : 0; if (hull && hull != st.hull && !Owns(s, st.hull)) continue;
			if (Unlock(s, U(i))) { first(std::string("unlock ") + Unlocks[i].name); if (hull == st.hull) hullAt = t; if (i == int(U::Works)) worksAt = t; } }
		beaconPay(); if (orderJob) plan(); else if (late()) lateGame();
		life();
		if (!orderJob && Stored(s) > StoreCap(s) * .9 && s.cash < 5000) { for (int i = 1; i < NRaw; i++) Sell(s, Item(i), s.store[i]); Dump(s, Item::Rock, s.store[0]); }  // full and broke: everything goes
		// sell what nothing needs
		for (int i = 1; i < NItems; i++) { double keep = want(Item(i)); if (st.factory) for (auto& r : Recipes) { if (r.alt || !count(r.at)) continue; for (auto q : r.in) if (int(q.item) == i && q.n > 0) keep = std::max(keep, i < NRaw ? 14. : 5 * q.n); } if (!st.factory && i < NRaw) keep = 0; if (i == int(Item::Propellant)) keep += 8; if (i >= int(Item::Relief) && i < int(Item::Drone)) keep += 3; if (i == int(Item::Drone)) keep = std::max(keep, 6.); keep += aside(Item(i)); if (orderJob && i < NRaw) {
    if (i <= int(Item::Silicate)) keep = std::min(keep, orderJob == 8 ? 2. : 6.);
    else if (i == int(Item::Presolar) || i == int(Item::Icosahedrite)) keep = 0;
    else keep = i == int(Item::Lonsdaleite) ? .4 : 9;
   }
   if (orderJob == 8 && i < NRaw) {
    if (Item(i)==Item::IronOre && !Has(s,U::Smelting)) keep = FirstIron;
    else if (Has(s,U::Smelting)) keep = OrderShortfall(s)[i] > 0 ? s.store[i] : 0;
    else keep = 0;
   } else if (s.queueOrder) keep = std::max(keep,need[i]);
   double x = s.store[i] - keep; if (x > 0 && s.demand[i] > .45) { double v = Sell(s, Item(i), x); earned += v; } }
		if (Has(s, U::Heron) && !s.ship) {
            const double before = s.fuel;
            if (Swap(s, 1) && orderJob) s.fuel = std::min(before, s.fuel);
        } if (!orderJob && late()) choose();
		if (s.lien <= 0 && lien < 0) { lien = t; first("lien cleared"); }
		if (s.store[0] > 25) Dump(s, Item::Rock, s.store[0] - 22);
		if (!st.factory) { supply(); return; }
		for (int i = 0; i < int(s.yard.size()); i++) if (s.yard[i].health < .6) Mend(s, i);
		if (s.cash > 120000 && !late()) for (Item x : {Item::Copper, Item::Polymer, Item::Steel, Item::Circuit, Item::Motor}) if (want(x) > 0 || x < Item::Frame) { double lack = std::max(0., std::min(want(x), 6.) + (x < Item::Frame ? 2 : 0) - s.store[int(x)]); if (lack > .5) Buy(s, x, std::ceil(lack)); }
		double floor = 3e5; if (late()) { double next = 1e18; for (int k = 0; k < NUnlocks; k++) { auto& d = Unlocks[k]; if (!s.has[k] && Open(k) && (d.need1 < 0 || s.has[d.need1]) && (d.need2 < 0 || s.has[d.need2])) next = std::min(next, d.credits); } if (next < 1e17) floor = std::max(floor, next * 1.05); }
		if (!orderJob && late()) for (int i = int(Item::Water); i < NItems; i++) { const double each = Items[i].price * BuyMarkup, n = std::ceil(std::min({direct[i] - s.store[i], 6., (s.cash - floor) / (each + 1)}) - .3); if (Items[i].buyable && each < std::max(30000., s.cash * .08) && n > 0) { Buy(s, Item(i), n); bought += n * each; spent[i] += n; } }  // rich and short of something: pay the markup, as a person would
		if (late()) for (M m : {M::Assembly, M::Separator}) if (Allowed(s, m) && !count(m) && s.cash > 1.3 * Machines[int(m)].credits && s.store[int(Item::Frame)] >= 4 && s.store[int(Item::Circuit)] >= 4 && s.store[int(Item::Motor)] >= Machines[int(m)].motors) { if (put(m)) { first(std::string("built ") + Machines[int(m)].name); continue; } for (M dup : {M::SinterPress, M::Electrolyser, M::GlassFurnace, M::PolymerReactor}) if (count(dup) > 1) { for (int i = int(s.yard.size()) - 1; i >= 0; i--) if (s.yard[i].type == dup) { Remove(s, i); break; } break; } }  // no room: clear a spare machine, which costs nothing
		for (int k = 0; k < 6; k++) { // power, cooling, storage, then the next machine type
			Tick(s, .001); bool hot = false; for (auto& m : s.yard) hot |= !std::strcmp(m.why, "Running hot: add radiators"); if (s.use > s.power * .95 && put(Allowed(s, M::Reactor) && s.use > 500 && !count(M::Reactor) ? M::Reactor : M::Solar)) continue; if (hot && (!orderJob || count(M::Radiator) < 12) && put(M::Radiator)) continue; if (Stored(s) > StoreCap(s) * .7 && put(Allowed(s, M::Silo) ? M::Silo : M::Hopper)) continue;
			bool did = false; for (M m : {M::Smelter, M::Electrolyser, M::Fabricator, M::GlassFurnace, M::PolymerReactor, M::Assembly, M::SinterPress, M::Separator, M::Hangar, M::MassDriver, M::AutoCutter}) if (Allowed(s, m) && count(m) < (orderJob == 8 ? 1 : orderJob ? (m == M::Smelter || m == M::Fabricator ? 2 : 1) : m >= M::Hangar || m == M::Separator ? 1 : 1 + (s.cash > 90000) + (s.cash > 220000) + (s.cash > 500000)) && s.cash > 1.3 * Machines[int(m)].credits && put(m)) { first(std::string("built ") + Machines[int(m)].name); did = true; break; } if (did) continue;
			if (orderJob == 13 && Allowed(s,M::Watch) && !count(M::Watch)) put(M::Watch);
   if (st.defend) for (M m : {M::Net, M::Watch, M::Vault, M::Fence}) if (Allowed(s, m) && count(m) < 1 && s.cash > 3 * Machines[int(m)].credits && put(m)) { did = true; break; } if (!did) break; }
		for (int i = 0; i < int(s.yard.size()); i++) { auto& m = s.yard[i]; if (s.queueOrder || m.recipe < 0 || (m.has && !(late() && lack(Recipes[m.recipe].out) <= 0))) continue; int best = -1; double bs = 0; for (int r = 0; r < NRecipes; r++) { auto& R = Recipes[r]; if (R.at != m.type || !RecipeAllowed(s, r)) continue; bool ok = true; for (auto q : R.in) ok &= s.store[int(q.item)] - (late() && lack(R.out) <= 0 ? direct[int(q.item)] : 0) >= q.n; if (orderJob && R.out >= Item::Relief && R.out != Item::Drone) continue; if (late() && R.at == M::Fabricator && R.in[1].item == Item::Block) ok &= s.store[int(Item::Block)] >= direct[int(Item::Block)] + 6; if (!ok) continue; double w = want(R.out), sc = late() ? (lack(R.out) > 0 ? 3 + lack(R.out) / (need[int(R.out)] + 1) : s.store[int(R.out)] < 2 ? .5 : .1) * (1 + .3 * Rand(s)) : (s.store[int(R.out)] < w ? 3 : 1) * (1 + .3 * Rand(s)) * s.demand[int(R.out)]; if (R.out >= Item::Relief && R.out != Item::Drone && s.store[int(R.out)] >= 3) sc *= .2; if (sc > bs) { bs = sc; best = r; } } if (best >= 0 && best != m.recipe && (!m.has || lack(Recipes[best].out) > 0)) SetRecipe(s, i, best); }
		for (int j = 0; j < 3; j++) if (s.drones[j] < 2 && s.store[int(Item::Drone)] > want(Item::Drone)) Assign(s, j, 1);
		if (!orderJob && Has(s, U::Outposts) && st.rigs) { for (int i = 0; i < int(s.sites.size()); i++) if (s.sites[i].tonnes > 45 && s.sites[i].heard >= 4 && s.sites[i].sold < 0 && s.cash > 1e5 && Settle(s, i)) { first("first outpost"); for (int k = 0; k < 2; k++) Shield(s, int(s.outposts.size()) - 1); break; } }
	}
	void supply() {  // no machines of its own: it buys what the charter, a fitting or a sail asks for, at the markup, once it can afford to
		auto get = [&](Item i, double n, double keep) { const double each = Items[int(i)].price * BuyMarkup, miss = n - s.store[int(i)], spare = s.cash - keep - TankCap(s) * FuelPrice(s) * 2, k = std::min(std::ceil(miss), std::floor(spare / each)); if (!Items[int(i)].buyable || k <= 0) return;
			// A miner can deliver the order in batches when the hopper is small.
			const double lot = i < Item::Frame ? std::min(k, std::floor(StoreCap(s) - Stored(s) + 1e-6)) : k;
			if (lot > 0 && Buy(s, i, lot)) bought += lot * each; };
		for (int k = 0; k < NUnlocks; k++) if (shops(k) && !s.has[k] && Open(k) && (Unlocks[k].need1 < 0 || s.has[Unlocks[k].need1]) && (Unlocks[k].need2 < 0 || s.has[Unlocks[k].need2]) && s.cash > Unlocks[k].credits + Unlocks[k].parts * Items[int(Unlocks[k].part)].price * BuyMarkup && Rank(s, Unlocks[k].rock) >= Unlocks[k].rank) { get(Unlocks[k].part, Unlocks[k].parts, Unlocks[k].credits); if (Unlock(s, U(k))) first(std::string("unlock ") + Unlocks[k].name); }
		double keep = 12000; for (int i : Offers(s)) { keep += Life[i].price; break; } if (s.phase < NPhases && s.cash > 20000) for (int k = 0; k < 4; k++) { auto q = Phases[s.phase].need[k]; if (q.n > 0) get(q.item, q.n - s.given[k], keep); }
	}
	bool shops(int i) const { const U x = U(i); return Unlocks[i].branch == Branch::Ship || Unlocks[i].branch == Branch::Fleet || x == U::Fabrication || x == U::Smelting || x == U::GlassWorks || x == U::Electrolysis || x == U::Sintering || x == U::Polymers || x == U::Assembling; }  // a fitting, a ship, or a drawing one of them hangs on
	double taste(const Site& a) { double v = 0; if (a.left > 0 && a.heard >= 2 && lack(a.vein) > 0) v += 3; for (int k = 1; k < 5; k++) v += Rocks[int(a.rock)].mix[k] * std::min(1., lack(Item(k)) / 40) * 1.5; if (s.ship == 2 && a.rock == Rock::Monolith) v += 3; if (s.ship == 4 && a.rock == Rock::Icy) v += 3; return v; }
	void lateGame() {  // gifts, the Works, sails, the water, the second yard
		plan(); if (!s.water && s.phase >= 3) { Settle_(s, st.water); first("the water"); }
		for (int w = 0; w < NWorks; w++) { for (int turn = 0; turn < 8; turn++) for (int k = 0; k < 4; k++) { const Item q = Works_[w].stages[std::min(s.works[w].stage, NStages - 1)].need[k].item; GiveWork(s, w, k, s.store[int(q)] - reserve(q)); } if (RaiseWork(s, w)) { stages++; first(std::string("works ") + Works_[w].name + " " + std::to_string(s.works[w].stage)); if (stages == NWorks * NStages) worksDone = t; } }
		plan(); for (int k = 0; k < 4; k++) if (s.sails < NSails) { auto q = SailNeed(s.sails)[k]; if (q.n > 0 && need[int(q.item)] - s.store[int(q.item)] <= 0) GiveSail(s, k, 1e9); } if (worksDone > 0) for (int k = 0; k < 4; k++) GiveSail(s, k, 1e9); if (LaunchSail(s)) first("first sail"); plan();
		if (Has(s, U::SecondYard)) { int best = -1; double bs = 0; for (int r = 0; r < FirstAlt; r++) { if (!Allowed(s, Recipes[r].at) || !RecipeAllowed(s, r)) continue; bool ok = true; for (auto q : Recipes[r].in) if (q.n > 0) ok &= s.store[int(q.item)] >= q.n * 2; const double v = lack(Recipes[r].out) / Recipes[r].n * Recipes[r].hours; if (ok && v > bs) { bs = v; best = r; } } if (best >= 0 && best != s.line && s.lineWait <= 0 && (!s.lineHas || lack(Recipes[s.line].out) <= 0) && SetLine(s, best)) first("second yard at work"); }
	}
	void choose() {  // the ship for the next trip: the one whose rock we want, with a turn for each
		if (Load(s) > .001) return; int best = 1; double bv = lack(Item::IronOre) / 40 + lack(Item::Sulfide) / 5 + lack(Item::PgmOre) / 5 + 1; if (Owns(s, 2)) { double v = 1.5 + lack(Item::Silicate) / 40 + lack(Item::Chromite) / 6 + lack(Item::RareEarth) / 3; if (v > bv) { bv = v; best = 2; } } if (Owns(s, 4)) { double v = 1.2 + lack(Item::Ice) / 30 + lack(Item::Propellant) / 8 + lack(Item::Ammonia) / 6 + lack(Item::Presolar); if (v > bv) { bv = v; best = 4; } } if (Owns(s, 3) && s.surveyDemand > .8) best = 3;
		if (best != s.ship && Swap(s, best)) Refuel(s);
	}
	void surveys() {  // the Tern: a round of soundings, then sell every rock we would not want to cut ourselves
		int n = 0; for (int i = 0; i < int(s.sites.size()) && n < 9; i++) { auto& a = s.sites[i]; if (a.zone > s.phase || a.outpost || a.sold >= 0 || a.tonnes < 12 || a.heard >= 4) continue; auto c = Begin(s, a); while (a.heard < 4) { Sound(s, c, &a); pass(5); } pass(16); Burn(s, 20); n++; }
		for (int i = 0; i < int(s.sites.size()); i++) if (s.surveyDemand > .5 && !(s.sites[i].left > 0 && lack(s.sites[i].vein) > 0)) if (const double v = SellSurvey(s, i); v > 0) { earned += v; first("first survey sold"); }
	}
	double cut(Site& a, Crack& c) {  // one crack, up to the moment of letting go. Returns seconds
		constexpr double step = 1./60;
        double tgt = c.est + st.aim * (Rand(s) + Rand(s) + Rand(s) - 1.5), sec = 0;
		while (c.strain < tgt || (c.wedged && Uneven(c) > LevelSet - .02 + st.aim * .3 && c.strain < c.hi)) { c.rest = c.strain2 > c.strain + .03; if (c.wedged && c.shift <= 0 && c.wedge[c.at] > c.wedge[LowWedge(c)] + (c.strain < tgt - .12 ? .11 : .035) + st.aim * .3) { while (c.at != LowWedge(c)) NextWedge(c); } if (!Heat(s, c, step)) { Cool(s, 2, false); pass(2); } if (Bag(s, c, a, step) > 0) first("first vapour"); sec += step; if (c.strain >= .985) break; } return sec;
	}
	int quest = -1, legs = 0, tries = 0, beat = 0; std::array<int, MaxNamed> had{};  // the named rock being tried, trips spent on it, tries made
	void rumours() {  // somebody who has seen nothing new for a while goes after a named rock, as the chart suggests
		if (quest >= 0) { const auto& a = s.attempt; const bool won = s.best[quest] >= Named[quest].target; if (won && !seen[std::string("named ") + Named[quest].name]) { first(std::string("named ") + Named[quest].name); beat++; } if (won || a.over || ++legs > 6) quest = -1; else return; }
		if ((late() ? t - fresh < .9 : t - last < 2.5) || st.soundings < 1) return; int low = 99; for (int i = 0; i < NNamed; i++) if (!CanTry(s, i) && s.best[i] < Named[i].target && had[i] < 4 && had[i] < low) { low = had[i]; quest = i; } if (quest >= 0) { had[quest]++; tries++; legs = 0; Try(s, quest); if (had[quest] == 1) real(std::string("a new rock: ") + Named[quest].name); }
	}
	double asked(const Site& a) const { if (s.ask.row < 0) { double v = 0; for (int k : Offers(s)) { const auto& q = Life[k].ways[leaning(k) - 1]; if (q.what < 5 && s.store[q.what] < q.n) v = 5 * Rocks[int(a.rock)].mix[q.what]; break; } return saving() ? 0 : v; } const auto& q = Life[s.ask.row].ways[s.life[size_t(s.ask.row)] - 2]; return q.task == LifeTask::Clean && q.what == int(a.rock) ? 3 : q.task == LifeTask::Bring && q.what < 5 ? 2 * Rocks[int(a.rock)].mix[q.what] : 0; }
	void rounds() {  // the rigs: what they hold comes home with the hauler or in the hold, and a rig on a finished rock moves on
		for (int i = int(s.outposts.size()) - 1; i >= 0; i--) if (s.sites[size_t(s.outposts[size_t(i)].site)].tonnes < 2 && Recall(s, i)) moved++; else if (s.outposts[size_t(i)].health < .6) MendRig(s, i);
		std::map<int, double> now; for (const auto& o : s.outposts) { rigs++; const auto& a = s.sites[size_t(o.site)]; now[o.site] = a.tonnes; if (bore.count(o.site) && bore[o.site] > a.tonnes) { const double q = (bore[o.site] - a.tonnes) * GradeYield[int(a.grade)] * DroneYield; for (int k = 1; k < 5; k++) { rigTons += Rocks[int(a.rock)].mix[k] * q; rigWorth += Rocks[int(a.rock)].mix[k] * q * Items[k].price; } } } bore = now;
	}
	void sortie() {
  if (orderJob && s.fuel < TankCap(s) * .6) {
      // Sell small lots at the live bid before departure, even below normal reserves.
      for (int i = 1; i < int(Item::Frame) && s.fuel + s.cash / FuelPrice(s) < TankCap(s) * .65; ++i) {
          if (Item(i) == Item::Propellant || Item(i) == Item::Steel) continue;
          while (s.store[i] > .005 && s.fuel + s.cash / FuelPrice(s) < TankCap(s) * .65)
              earned += Sell(s, Item(i), 1);
      }
      PaidRefuel(s);
  }
  if (orderJob == 8 && Has(s,U::Smelting)) { s.queueOrder = true; s.queueJob = 8; }
  else if (orderJob) s.queueOrder = charter() && (orderJob == 17 || (orderJob == 20 && count(M::Separator)) || (orderJob == 14 && count(M::Assembly) && count(M::SinterPress)) || (orderJob == 8 && count(M::Fabricator) && count(M::GlassFurnace)));
		if (s.ship == 3 && late()) surveys(); trips[s.ship]++;
		sorties++; Refresh(s); if (!orderJob) rounds(); int zone = 0; for (int z = 0; z <= std::min(s.phase, NZones - 1); z++) if (Rand(s) < .6) zone = z; if (s.ask.row >= 0) if (const auto& q = Life[s.ask.row].ways[s.life[size_t(s.ask.row)] - 2]; q.task == LifeTask::There && Rand(s) < .7) zone = q.what; if (s.fuel < TankCap(s) * .6) { zone = 0; quest = -1; } if (fixed >= 0) zone = fixed; int pick = -1; double bv = -1; for (int i = 0; i < int(s.sites.size()); i++) { auto& a = s.sites[i]; if (a.zone != zone || (orderJob && a.mark) || a.named >= 0 || a.tonnes < 4 || a.outpost || a.sold >= 0 || (Rocks[int(a.rock)].spin > 0 && !Has(s, U::SpinMatch))) continue; double v = GradeYield[int(a.grade)] * (1 + Rand(s) * .8) + (a.left > 0 && a.heard ? 1.5 : 0) + (late() ? taste(a) : 0) + asked(a); if (v > bv) { bv = v; pick = i; } } if (!orderJob && s.fuel >= TankCap(s) * .6) rumours(); if (quest >= 0) for (int i = 0; i < int(s.sites.size()); i++) if (s.sites[i].named == quest && s.sites[i].tonnes >= 1) { pick = i; zone = Named[quest].zone; } if (orderJob >= 12 && Has(s,U::Fabrication)) {
   double best = .1;
   for (int i = 0; i < int(s.sites.size()); ++i) {
    const auto& a = s.sites[i];
    if (!a.saved || !a.zone || a.mark || a.named >= 0 || a.sold >= 0 || a.outpost ||
        a.tonnes < 4 || a.left < .05 || a.vein == Item::Rock || Rocks[int(a.rock)].spin ||
        s.fuel < BurnFuel(s, 2 * (140 + 45 * a.zone))) continue;
    double target = 0;
    switch (a.vein) {
     case Item::Sulfide: target = 5 - s.store[int(Item::Copper)]; break;
     case Item::Ammonia: if (orderJob == 14) target = 3 - s.given[3] * 1.45; break;
     case Item::RareEarth: target = 4 - s.store[int(Item::Magnet)]; break;
     case Item::Chromite: target = 8 - s.store[int(Item::Alloy)]; break;
     case Item::PgmOre: target = 5 - s.store[int(Item::Pgm)] * 15; break;
     case Item::Lonsdaleite: target = .4; break;
     default: continue;
    }
    const double score = std::min(a.left, target - s.store[int(a.vein)]);
    if (score > best) { best = score; pick = i; zone = a.zone; }
   }
  }
  if (orderJob == 8) {
   const auto deficit = OrderShortfall(s);
   double best = 0;
   for (int i=0; i<int(s.sites.size()); ++i) {
    const auto& a = s.sites[i];
    if (a.zone || a.mark || a.outpost || a.named >= 0 || a.tonnes < 4 || a.sold >= 0 || Rocks[int(a.rock)].spin) continue;
    double score = 0;
    for (int k=1;k<=4;++k) score += deficit[k]*Rocks[int(a.rock)].mix[k];
    if (!Has(s,U::Smelting)) score = a.rock == Rock::Metal ? 1 : 0;
    if (score > best) { pick=i; best=score; }
   }
  }
  if (pick < 0) return; auto better = [&]() { int q = -1; double b = -1; for (int i = 0; i < int(s.sites.size()); i++) { auto& a = s.sites[i]; if (a.zone != zone || (orderJob && a.mark) || a.named >= 0 || a.tonnes < 12 || a.outpost || a.sold >= 0) continue; const double v = taste(a) + (a.left > 0 && a.heard ? 1.5 : 0) + Rand(s); if (v > b) { b = v; q = i; } } return q; };
		int guard = 0; const double leg = Hull(s).leg; double dv = 140 + zone * 45;
        if (orderJob && Margin(s, 2 * dv) < .1) {
            zone = 0;
            dv = 140;
            pick = better();
            if (pick < 0 || Margin(s, 2 * dv) < .08) return;
        }
        pass(25 + Dist(s.sites[pick]) / 70 * leg); Burn(s, dv);
		while (guard++ < 60) { if (late() && s.sites[pick].named < 0 && s.sites[pick].tonnes < 1 && Load(s) < HoldCap(s) * .7 && Margin(s, dv) > .2) { const int q = better(); if (q >= 0) { pick = q; pass(40); Burn(s, 40); } } auto& a = s.sites[pick]; if (a.tonnes < 1 || Load(s) > HoldCap(s) * .94 || Margin(s, dv) < .08) break; auto c = BeginCut(s, a, orderJob ? orderJob : 8);  // The first charter is job 8, after the teaching cuts.
            if (a.named >= 0 && s.attempt.over) break; for (int k = a.heard; k < st.soundings; k++) { Sound(s, c, &a); pass(6); }
			pass(cut(a, c) + 4); Cool(s, 12, false); auto how = Let(s, c); if (how <= Release::Slip) continue;
			if (c.wedged) { wedged++; blocks += how == Release::Clean && c.slab; wedgeBursts += how == Release::Burst; }
			double q = std::min(a.tonnes, (1.6 + 1.6 * Rand(s)) * PieceSize(c)); if (orderJob && s.fuel < BurnFuel(s, dv + 14) * (1 + std::min(q, HoldCap(s) - Load(s)) / Mass(s))) break;
            if (c.slab) first(c.wedged ? "first block" : "first slab"); a.tonnes -= q; bool br = false; auto p = Assay(s, a, q, how, &br); if (br) first("first bright split"); if (how == Release::Burst) { s.hull = std::max(.1, s.hull - .05 * Zones[zone].risk * (s.ship ? 2 : 1)); if (s.ship) { double wait = Has(s, U::HeatVanes) ? 7 : 14; Cool(s, wait, false); pass(wait); } } bool dr = s.drones[0] > 0; pass(dr ? 6 : Has(s, U::CatchNet) ? 9 : 18); Take(s, p); Burn(s, 14); if (s.drones[1] > 0 && Load(s) > HoldCap(s) * .8) { Dock(s, true); }
			if (Load(s) > HoldCap(s) * .9 && Has(s, U::Depots) && guard < 50) for (int o = 0; o < int(s.outposts.size()); o++) if (s.sites[s.outposts[o].site].zone == zone && Tender(s, o) > 5) { pass(25); first("first depot stop"); break; } }
		if (int(sorties) % 9 == 0) for (int w = 0; w < int(s.wrecks.size()); w++) if (!s.wrecks[w].done && s.wrecks[w].zone <= s.phase) { pass(180); Salvage(s, w, true); first("drawing " + std::to_string(w)); break; }
		if (!Has(s, U::OutpostHauler)) for (int o = 0; o < int(s.outposts.size()); o++) if (s.sites[size_t(s.outposts[size_t(o)].site)].zone == zone && s.outposts[size_t(o)].stored > 8 && Load(s) < HoldCap(s) * .8 && (!orderJob || s.fuel >= BurnFuel(s,dv) * (1 + (HoldCap(s) - Load(s)) / Mass(s)))) { Collect(s, o); pass(30); }  // by hand until the haulers fly
		pass(30 + Dist(s.sites[pick]) / 60 * leg); if (orderJob && Margin(s, dv) < 0) {
            stranded = true;
            return;
        }
        if (Margin(s, dv) < 0) Rescue(s); else Burn(s, dv);
	}
	void run(double hours) { for (auto& x : s.keep) x = 0; while (t < hours) { const double was = t; const int ship = s.ship; if (st.mine) sortie(); else pass(600); dock(); look(); hrs[ship] += t - was; if (at45 <= 0 && t >= 45) at45 = earned; bool done = true; for (int i = 0; i < NUnlocks; i++) done &= !Open(i) || s.has[i]; if (done && all < 0) all = t; } if (t - last > gap && all < 0) { gap = t - last; gapAt = last; } }
};
}
