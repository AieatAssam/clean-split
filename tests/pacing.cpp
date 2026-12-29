// Plays the real rules with simple bots to find dead stretches, runaway income and dominated choices. Times are player hours.
#include "../Game/Source/Overburden/Rules/Goals.cpp"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include "../Game/Source/Overburden/Rules/Backers.h"
#include <future>
#include <map>
#include <string>
#include <vector>
using namespace ob;
#include "FactoryBot.h"
using namespace factorytest;
static double Mid(std::vector<double> v) { std::sort(v.begin(), v.end()); return v[v.size() / 2]; } static double Top(const std::vector<double>& v) { return *std::max_element(v.begin(), v.end()); }
static Bot Go(Style st, uint32_t seed, double hours) { Bot b{st, State{}}; b.s.rng = seed; b.bent = int(seed >> 1); b.run(hours); b.Gap(b.t); b.calm.push_back({b.t, b.t - b.fresh}); return b; }
struct Sum { int told = 0, held = 0, vows[2] = {}, kept[2] = {}; std::vector<double> rigs, rigShare, moved; std::vector<double> dull[4], usual[4], deeds, ranks, three, more, inc, lien, p1, p2, p3, p4, e45, f45, g[4], hull, works, done, stages, firsts, clean, tows, un, early; std::vector<std::vector<std::pair<double, double>>> all; };
static uint32_t FirstSeed = 777;  // the tuning set. The wide check uses others
static Sum Many(Style st, int seeds, double hours) {
	std::vector<std::future<Bot>> go; for (int k = 0; k < seeds; k++) go.push_back(std::async(std::launch::async, Go, st, FirstSeed + uint32_t(k) * 1009u, hours));
	Sum r; auto never = [&](double x) { return x > 0 ? x : 999; }; for (int k = 0; k < seeds; k++) { Bot b = go[size_t(k)].get(); r.all.push_back(b.calm); r.told += b.told; r.held += b.held; for (int j = 0; j < 2; j++) { r.vows[j] += b.vows[j]; r.kept[j] += b.kept[j]; } r.rigs.push_back(b.rigs / std::max(1, b.sorties)); r.rigShare.push_back(100 * b.rigWorth / std::max(1., b.earned)); r.moved.push_back(b.moved); r.early.push_back(b.early[1]); r.inc.push_back(b.earned / hours); for (int j = 0; j < 4; j++) { r.dull[j].push_back(b.dull[j]); std::sort(b.waits[j].begin(), b.waits[j].end()); r.usual[j].push_back(b.waits[j].empty() ? 0 : b.waits[j][b.waits[j].size() * 9 / 10]); } r.deeds.push_back(b.nDeeds); r.ranks.push_back(b.nRanks); r.three.push_back(100. * b.three / std::max(1, b.looks)); r.more.push_back(100. * b.more / std::max(1, b.looks)); r.lien.push_back(never(b.lien)); r.p1.push_back(never(b.phase[1])); r.p2.push_back(never(b.phase[2])); r.p3.push_back(never(b.phase[3])); r.p4.push_back(never(b.phase[4])); r.e45.push_back(b.at45); r.f45.push_back(b.first45); for (int j = 0; j < 4; j++) r.g[j].push_back(b.block[j]); r.hull.push_back(never(b.hullAt)); r.works.push_back(never(b.worksAt)); r.done.push_back(never(b.worksDone)); r.stages.push_back(b.stages); r.firsts.push_back(b.firsts); r.clean.push_back(100. * b.s.clean / std::max(1, b.s.cracks)); r.tows.push_back(b.s.rescues); int un = 0; for (int i = 0; i < NUnlocks; i++) un += b.s.has[i]; r.un.push_back(un); } return r;
}
static void Row(const char* n, const Sum& r) { printf("%-16s %7.0f %5.1f | %5.1f %5.1f %5.1f %5.1f | %5.0f %5.0f %5.0f %4.0f | %4.1f/%4.1f %5.1f/%5.1f %5.1f/%5.1f | %4.0f %4.0f %4.0f%% %3.0f\n", n, Mid(r.inc), Mid(r.lien), Mid(r.p1), Mid(r.p2), Mid(r.p3), Mid(r.p4), Mid(r.hull), Mid(r.works), Mid(r.done), Mid(r.stages), Mid(r.g[0]), Top(r.g[0]), Mid(r.g[1]), Top(r.g[1]), Mid(r.g[2]), Top(r.g[2]), Mid(r.firsts), Mid(r.un), Mid(r.clean), Mid(r.tows)); }
static void Felt(const Sum& r) { static const char* w[] = {"0-10 h", "10-60", "60-120", "120 on"}; printf("  waits for anything new, minutes, nine in ten within / longest: "); for (int j = 0; j < 4; j++) printf("%s %.0f / %.0f%s", w[j], Mid(r.usual[j]) * 60, Mid(r.dull[j]) * 60, j < 3 ? ", " : "\n"); printf("  %.0f deeds, %.0f ranks; three kinds of goal at %.0f%% of dockings; one more load finishes something at %.0f%%\n", Mid(r.deeds), Mid(r.ranks), Mid(r.three), Mid(r.more)); if (r.told > 0) printf("  one more load named an ore, and the bot happened to bring that much, %2$d times: it was right in %1$.0f%%\n", 100. * r.held / r.told, r.told); if (r.vows[0] && r.vows[1]) printf("  a purchase it promised could be paid for at the next docking %.0f%% of %d times, and the crew was done %.0f%% of %d times\n", 100. * r.kept[0] / r.vows[0], r.vows[0], 100. * r.kept[1] / r.vows[1], r.vows[1]); }
// strict waits: pooled over every yard, a wait belongs to a stretch when any of it falls there
static void Calm(const Sum& r, double from, double to, double& most, double& worst, double& nine) { std::vector<double> w; worst = nine = most = 0; int over = 0; for (auto& y : r.all) for (auto& q : y) if (q.first > from && q.first - q.second < to) { w.push_back(q.second); worst = std::max(worst, q.second); over += q.second > 1.5; } if (w.empty()) return; std::sort(w.begin(), w.end()); nine = w[w.size() * 9 / 10]; most = double(w.size()) / double(r.all.size()); }
static void Strict(const Sum& r) { static const double e[] = {0, 1, 10, 60, 120, 200, 300}; printf("  something to do, find, choose or see built. minutes, nine in ten within / the worst of any yard, and how many: "); for (int j = 0; j < 6; j++) { double n, w, q; Calm(r, e[j], e[j + 1], n, w, q); printf("%.0f-%.0f h %.0f / %.0f (%.0f)%s", e[j], e[j + 1], q * 60, w * 60, n, j < 5 ? ", " : "\n"); } int ok = 0; for (double x : r.early) ok += x > 0; printf("  two new things between minutes 24 and 42 in %d of %d yards\n", ok, int(r.early.size())); }
// the same yards with and without finds and callers: they may not hold up the first evening
static int Held(const Sum& r) {  // what no yard of any player may break
	int bad = 0, late = 0; for (double x : r.early) late += x < 0; if (late) { bad++; printf("FAIL %d yards without two new things between minutes 24 and 42\n", late); }
	for (const auto& [from, to] : {std::pair{0., 60.}, std::pair{60., 120.}, std::pair{120., 200.}, std::pair{200., 300.}}) { double n, w, q; Calm(r, from, to, n, w, q); if (w > 3) { bad++; printf("FAIL some yard waits more than 3 h for anything new, %.0f to %.0f h\n", from, to); } } return bad;
}
static int Evening(const Style& st, int seeds) {
	static const char* What[] = {"unlock Smelting", "unlock Heron"}; int bad = 0; std::vector<double> at[2][2];
	for (int on = 0; on < 2; on++) { LifeOn = on; std::vector<std::future<Bot>> go; for (int k = 0; k < seeds; k++) go.push_back(std::async(std::launch::async, Go, st, FirstSeed + uint32_t(k) * 1009u, 45.)); for (auto& x : go) { Bot b = x.get(); for (int j = 0; j < 2; j++) at[on][j].push_back(b.when.count(What[j]) ? b.when[What[j]] : 45); } } LifeOn = true;
	for (int j = 0; j < 2; j++) { double with = 0, without = 0, sq = 0; for (int k = 0; k < seeds; k++) { const double a = at[1][j][size_t(k)], b = at[0][j][size_t(k)]; with += a / seeds; without += b / seeds; sq += (a - b) * (a - b) / seeds; } const double d = with - without, err = std::sqrt(std::max(0., sq - d * d) / seeds); printf("  %s after %.2f h, %.2f in the same yards without finds and callers: %+.2f, give or take %.2f\n", j ? "the first ship" : "Smelting", with, without, d, err); if (d > 2 * err + .02) { bad++; printf("FAIL %s comes later than without finds and callers\n", j ? "the first ship" : "Smelting"); } } return bad;
}
int main(int c, char** v) {
	LifeOn = true; const double hours = 300; const std::string how = c > 1 ? v[1] : ""; const Style play{"factory player", .045, 4, true, true, true}; int bad = 0;
	if (how == "factory") {
  Bot b{play, State{}};
  b.s.rng = c > 2 ? std::atoi(v[2]) : 4242;
  b.st.defend = false;
  // BACKER=1, 2 or 3 runs the same seeds with that charter and no early aid.
  const char* route = std::getenv("BACKER");
  for (int j : {8,12,13,14,16,17,20}) {
   b.orderJob = j;
   int start = b.sorties;
   while (!b.finished() && b.sorties-start < 1200) {
    b.sortie();
    if (b.stranded || b.s.rescues) {
     fprintf(stderr, "Job %d trip %d needed a tow\n", j, b.sorties);
     return 8;
    }
    b.dock();
    if (c > 3 && b.sorties%10 == 0) {
     printf("%d ",b.sorties);
     for (int k=0;k<4;k++) printf("%.0f ",b.s.given[k]);
     for (Item item : {Item::Steel,Item::Copper,Item::Frame,Item::Circuit,Item::Motor,Item::Alloy,Item::Pgm,Item::Magnet,Item::Core,Item::CutHead})
      printf(" %.1f/%.1f",b.s.store[int(item)],b.s.made[int(item)]);
     printf(" sep%d bay%d\n", b.count(M::Separator),b.count(M::Assembly));
    }
   }
   printf("job %d  %.2f h  %d trips (+%d)  %.0f cr, %zu machines\n",j,b.t,b.sorties,b.sorties-start,b.s.cash,b.s.yard.size());
   if (!b.finished()) {
    for(int i=0;i<NItems;i++) printf("%s %.1f made %.1f\n",Items[i].name,b.s.store[i],b.s.made[i]);
    for(auto& m : b.s.yard) if(m.recipe>=0) printf("%s %s\n", Items[int(Recipes[m.recipe].out)].name,m.why);
    return 1;
   }
   if (b.charter() && !Advance(b.s)) return 2;
   if (j == 8 && route && !backers::Sign(b.s,std::atoi(route))) return 6;
   if (j == 12 && !LaunchSail(b.s)) return 3;
   if (j == 16 && !Settle(b.s,RigRun(b.s))) return 4;
  }
  return b.s.phase == NPhases ? 0 : 5;
 }
 if (how == "v") { verbose = true; Style one = play; if (c > 5) one = std::atoi(v[5]) == 1 ? Style{"hand miner", .045, 4, false, true, false} : Style{"careless", .14, 0, true, true, false}; if (c > 4) one.way.fill(std::atoi(v[4])); Bot b = Go(one, c > 2 ? uint32_t(std::atoi(v[2])) : 777, c > 3 ? std::atof(v[3]) : hours); for (auto& m : b.s.yard) if (m.type > M::Radiator) printf("[%s %s %.2f %s h%.1f] ", Machines[int(m.type)].name, m.recipe < 0 ? "" : Items[int(Recipes[m.recipe].out)].name, m.rate, m.why, m.health); printf("\npower %.0f of %.0f, stored %.0f of %.0f\n", b.s.power, b.s.use, Stored(b.s), StoreCap(b.s)); for (int i = 0; i < NItems; i++) printf("%s: store %.1f need %.1f bought %.0f made %.0f mined %.0f; ", Items[i].name, b.s.store[i], b.need[i], b.spent[i], b.s.made[i], b.s.mined[i]); printf("\n"); for (int j = 0; j < 3; j++) { static const char* n[] = {"near", "middle", "far"}; printf("%s goal changed %d times;", n[j], b.swaps[j]); for (int k = 0; k < 5; k++) printf(" %s %d", KindNames[k], b.kinds[j][k]); printf("\n"); } for (int j = 0; j < 4; j++) printf("longest wait %.0f min; ", b.dull[j] * 60); printf("\nthree kinds %d of %d, one more load %d\n", b.three, b.looks, b.more); printf("trips"); for (int k : b.trips) printf(" %d", k); printf(" fuel paid %.0f; ", b.fuelPaid); for (int k = 0; k < 5; k++) if (b.trips[k]) printf("%s: %.2f h, %.1f t ore worth %.0f, fuel %.1f t; ", Ships[k].name, b.hrs[k] / b.trips[k], b.tons[k] / b.trips[k], b.worth[k] / b.trips[k], b.fuel[k] / b.trips[k]); printf("\nwedge sets %d, blocks %d, bursts %d", b.wedged, b.blocks, b.wedgeBursts); printf("\nsurveys %d for %.0f, sails %d, bought for %.0f, cash %.0f, cores %.0f, propellant %.0f\n", b.s.surveys, b.s.surveyPaid, b.s.sails, b.bought, b.s.cash, b.s.made[int(Item::Core)], b.s.made[int(Item::Propellant)]); if (b.s.phase < NPhases) for (int k = 0; k < 4; k++) printf("charter %s %.1f of %.0f\n", Items[int(Phases[b.s.phase].need[k].item)].name, b.s.given[k], Phases[b.s.phase].need[k].n); for (int w = 0; w < NWorks; w++) if (b.s.works[w].stage < NStages) for (int k = 0; k < 4; k++) { auto q = Works_[w].stages[b.s.works[w].stage].need[k]; if (q.n > 0) printf("%s %d: %s %.1f of %.1f, store %.1f\n", Works_[w].name, b.s.works[w].stage, Items[int(q.item)].name, b.s.works[w].given[k], q.n, b.s.store[int(q.item)]); } return 0; }
	const auto wide = [&](int n) { int wrong = 0; for (const Style& st : {play, Style{"hand miner", .045, 4, false, true, false}, Style{"careless", .14, 0, true, true, false}}) { printf("%s, %d yards\n", st.name, n); auto r = Many(st, n, 300); Strict(r); wrong += Held(r); wrong += Evening(st, n); } return wrong; };
	if (how == "wide") { FirstSeed = c > 2 ? uint32_t(std::atoi(v[2])) : 900001; bad = wide(c > 3 ? std::atoi(v[3]) : 44); printf("%d wrong\n", bad); return bad; }  // wide [first seed] [yards]: yards nobody tuned anything on, for all three players
	if (how == "evening") { FirstSeed = c > 2 ? uint32_t(std::atoi(v[2])) : 900001; const int n = c > 3 ? std::atoi(v[3]) : 300; for (const Style& st : {play, Style{"hand miner", .045, 4, false, true, false}, Style{"careless", .14, 0, true, true, false}}) { printf("%s, %d yards\n", st.name, n); bad += Evening(st, n); } return bad; }
	if (how == "ships") {  // each hull on her own, all tools fitted, one region at a time: list value of what she lands, less fuel at the dock price
		for (int z = 0; z < NZones; z++) for (int ship = 1; ship < 5; ship++) { double net = 0, vap = 0, sold = 0, tons = 0, h = 0; int n = 0; for (int k = 0; k < 5; k++) { Bot b{play, State{}}; auto& s = b.s; s.rng = 99 + k * 31; for (int q = 1; q < NZones; q++) MakeField(s, q); s.phase = 3; for (int i = 0; i < NUnlocks; i++) s.has[i] = Unlocks[i].branch == Branch::Ship || i == int(HullUnlock[ship]); s.cash = 1e9; s.lien = 0; Swap(s, ship); Refuel(s); b.fixed = z; const double c0 = s.cash; for (int j = 0; j < 40; j++, n++) { b.sortie(); for (int i = 0; i < NRaw; i++) { net += s.hold[i] * Items[i].price; tons += s.hold[i]; s.hold[i] = 0; } vap += s.vapour * VapourYield * Items[int(Item::Propellant)].price; s.vapour = 0; Refuel(s); } net += s.cash - c0; sold += s.surveyPaid; h += b.t; }
			printf("%-14s %-8s %5.1f t a trip, %4.2f h, net %6.0f cr/h, with vapour %6.0f (surveys %6.0f of it)\n", Zones[z].name, Ships[ship].name, tons / n, h / n, net / h, (net + vap) / h, sold / h); }
		return 0; }
	printf("medians of several seeds over %.0f h; 999: never. Gaps are the longest wait for something new that began in that stretch, median/worst\n%-16s %7s %5s | %5s %5s %5s %5s | %5s %5s %5s %4s | %9s %11s %11s | %4s %4s %5s %3s\n", hours, "player", "cr/h", "lien", "ph1", "ph2", "ph3", "ph4", "hull", "works", "built", "of25", "gap 0-60", "60-120", "120-200", "1sts", "own", "clean", "tow");
	if (how == "choice") { const char* H[] = {"Auk", "Tern", "Pelican"}; for (int h = 2; h < 5; h++) for (int w = 1; w < 4; w++) { Style s = play; s.hull = h; s.water = w; const std::string n = std::string(H[h - 2]) + ", " + (w == 1 ? "city" : w == 2 ? "Awning" : "W&P"); Row(n.c_str(), Many(s, 9, hours)); } return 0; }
	if (how == "rigs") { Style s = play; auto r = Many(s, 11, hours); Row("rigs out", r); s.rigs = false; Row("no rigs", Many(s, 11, hours)); for (int w = 1; w < 3; w++) { s = play; s.way[5] = w; Row(Benches[5].way[w - 1].name, Many(s, 11, hours)); } return 0; }
	if (how == "ways") {  // every fitting on its own against an empty bench, then both sets together
		auto base = Many(play, 7, hours); Row("empty benches", base); Felt(base); for (int b = 0; b < NBenches; b++) for (int w = 1; w < 3; w++) { Style s = play; s.way[b] = w; auto r = Many(s, 7, hours); { double d = 0; for (size_t k = 0; k < r.inc.size(); k++) d += r.inc[k] / base.inc[k] - 1; printf("%+5.1f%% yard by yard, %+5.1f%% ", 100 * d / r.inc.size(), 100 * (Mid(r.inc) / Mid(base.inc) - 1)); } Row(Benches[b].way[w - 1].name, r); } for (int w = 1; w < 3; w++) { Style s = play; s.way.fill(w); auto r = Many(s, 7, hours); { double d = 0; for (size_t k = 0; k < r.inc.size(); k++) d += r.inc[k] / base.inc[k] - 1; printf("%+5.1f%% yard by yard, %+5.1f%% ", 100 * d / r.inc.size(), 100 * (Mid(r.inc) / Mid(base.inc) - 1)); } Row(w == 1 ? "all first" : "all second", r); Felt(r); } return 0; }
	const Style styles[] = {play, {"hand miner", .045, 4, false, true, false}, {"careless", .14, 0, true, true, false}, {"idle", 0, 0, true, false, true}}; double inc[4]; for (int k = 0; k < 4; k++) { auto r = Many(styles[k], k == 3 ? 1 : 11, hours); inc[k] = Mid(r.inc); Row(styles[k].name, r); if (k < 3) { Felt(r); Strict(r); } if (!k) { printf("  rigs: %.1f at work on average, %.0f moved to a new rock, their ore is worth %.0f%% of what was earned\n", Mid(r.rigs), Mid(r.moved), Mid(r.rigShare)); if (Mid(r.rigs) < 1 || Mid(r.moved) < 2) { bad++; printf("FAIL nobody uses the rigs\n"); } printf("  first 45 h: %.0f cr earned, %.0f firsts\n", Mid(r.e45), Mid(r.f45)); if (Mid(r.g[0]) > 6) { bad++; printf("FAIL too long without anything new before 60 h\n"); } if (Mid(r.usual[0]) > .75) { bad++; printf("FAIL the first ten hours have dull stretches\n"); } } if (k < 2) for (const auto& [from, to] : {std::pair{60., 120.}, std::pair{120., 200.}, std::pair{200., 300.}}) { double n, w, q; Calm(r, from, to, n, w, q); if (q > 1.5) { bad++; printf("FAIL one wait in ten is over 90 minutes, %.0f to %.0f h\n", from, to); } }
		if (k < 3) bad += Held(r); if (k < 2 && (Mid(r.more) < 28 || Mid(r.more) > 50)) { bad++; printf("FAIL one more load should have something to say at about a third of dockings\n"); } if (k < 3 && r.held < r.told * .97) { bad++; printf("FAIL one more load says things that do not happen\n"); }
		if (k < 3 && Mid(r.three) < 99.9) { bad++; printf("FAIL not three kinds of goal at every docking\n"); } }
	bad += Evening(play, 28);
	if (inc[3] > inc[0] * .35) { bad++; printf("FAIL idling pays too well\n"); } if (inc[0] < inc[1]) { bad++; printf("FAIL factories are not worth building\n"); }
	printf("\nyards nobody tuned anything on\n"); FirstSeed = 900001; return bad + wide(44);
}
