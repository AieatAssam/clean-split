#include "Goals.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
namespace ob {
namespace ahead {  // these names stay in here: the engine may compile several files as one
std::string Low(std::string t) { if (t.size() > 1 && !(t[1] >= 'A' && t[1] <= 'Z')) t[0] = char(std::tolower(t[0])); return t; }
std::string Thousands(double v) { char b[32]; std::snprintf(b, 32, "%.0f", std::ceil(v - 1e-6)); std::string t = b; for (int i = int(t.size()) - 3; i > 0; i -= 3) t.insert(size_t(i), ","); return t; }
std::string Count_(double n) { char b[32]; if (n < 10 && std::abs(n - std::round(n)) > .05) { std::snprintf(b, 32, "%.1f", n); return b; } return Thousands(n); }
std::string Of(Item i, double n) { const bool parts = i >= Item::Block; return Count_(n) + (parts ? " " : " t of ") + Low(Items[int(i)].name) + (parts && n > 1.01 ? "s" : ""); }
std::string Title(U x) {  // as it reads after "buys"
	switch (x) { case U::TrimSaw: case U::CatchNet: case U::StrainGauge: case U::HeatVanes: case U::ColdBeam: case U::LongLens: case U::DropTank: case U::DockComputer: case U::PairedBeam: case U::TagGun: case U::DeepRacks: case U::HoldRacks: case U::GlassWorks: case U::CutterRig: case U::StormVault: case U::DeepEar: case U::DiamondHead: case U::Heron: case U::Specialist: case U::Auk: case U::Tern: case U::Pelican: case U::SecondYard: case U::StormCellar: case U::Foreman: return "the " + (x == U::Heron || x == U::Auk || x == U::Tern || x == U::Pelican ? std::string(Unlocks[int(x)].name) : Low(Unlocks[int(x)].name));
	case U::Works: return "the Works"; default: return Low(Unlocks[int(x)].name); }
}
constexpr double Trip0 = 4000;  // what a first trip is taken to be worth, until there has been one
struct Yield { double cash; double cuts; };
double Worth(const State& s) { return s.book.usual > 100 ? s.book.usual : Trip0; }
double Net(const State& s) { const double k = s.lien > 0 ? 1 - LienShare : 1; return std::max(500., Worth(s) * k * (s.split ? 1 - CrewShare : 1) - Hull(s).tank * .7 * FuelPrice(s) * .5); }
double Cuts(const State& s) { double n = 0; for (double x : s.book.learn) n += x; return std::max(4., n); }
double Loads(const State& s, Item i, double n) {  // trips to come by this much of something: mined, made or bought
	if (n <= 1e-9) return 0; const auto& d = Items[int(i)]; if (int(i) >= NRaw) return n * d.price * 1.5 / Worth(s);
	const double usual = s.book.haul[int(i)], one = d.tier >= Tier::VeryRare ? .05 : d.tier == Tier::Rare ? .5 : d.tier == Tier::Uncommon ? 1 : HoldCap(s) * .15; return n / std::max(usual, one);
}
// what still has to be bought before this can be made here, as a list of unlocks
void Chain(const State& s, int x, std::array<bool, NUnlocks>& want) { if (x < 0 || s.has[x] || want[x]) return; want[x] = true; Chain(s, Unlocks[x].need1, want); Chain(s, Unlocks[x].need2, want); }
void Chain(const State& s, Item i, std::array<bool, NUnlocks>& want, int deep = 0) {
	if (int(i) < NRaw || deep > 6) return; int r = 0; while (r < FirstAlt && Recipes[r].out != i) r++; if (r == FirstAlt) return; static const U at[] = {U::Electrolysis, U::Smelting, U::GlassWorks, U::Sintering, U::Polymers, U::Separation, U::Fabrication, U::Assembling}; static const M m[] = {M::Electrolyser, M::Smelter, M::GlassFurnace, M::SinterPress, M::PolymerReactor, M::Separator, M::Fabricator, M::Assembly};
	for (int k = 0; k < 8; k++) if (Recipes[r].at == m[k]) Chain(s, int(at[k]), want); for (auto q : Recipes[r].in) if (q.n > 0) Chain(s, q.item, want, deep + 1);
}
double Cost(const std::array<bool, NUnlocks>& want) { double c = 0; for (int i = 0; i < NUnlocks; i++) if (want[i]) c += Unlocks[i].credits; return c; }
struct Need { double loads = 0, got = 0, all = 0; std::string left; void Add(double have, double want, double trips, const std::string& t) { if (want <= 0) return; all++; got += std::clamp(have / want, 0., 1.); if (have + 1e-6 >= want) return; loads += trips; if (left.empty()) left = t; else if (left.find(" and ") == left.npos) left += " and " + t; else more = true; } bool more = false; Aim Out(Aim a) const { a.progress = all > 0 ? got / all : 1; a.loads = loads; a.ready = left.empty(); a.left = more ? left + ", among other things" : left; return a; } };
void Goods(const State& s, Need& n, const std::array<Stack, 4>& need, const std::array<double, 4>& given) { std::array<bool, NUnlocks> first{}; for (int k = 0; k < 4; k++) if (need[k].n > given[k] + s.store[int(need[k].item)]) Chain(s, need[k].item, first); n.loads += std::max(0., Cost(first) - s.cash * .5) / Net(s); for (int k = 0; k < 4; k++) if (const auto& q = need[k]; q.n > 0) { const double have = given[k] + s.store[int(q.item)]; n.Add(have, q.n, Loads(s, q.item, q.n - have), Of(q.item, q.n - have)); } }
bool Allows(const State& s, U x) { const auto& d = Unlocks[int(x)]; return !s.has[int(x)] && d.playable && (d.need1 < 0 || s.has[d.need1]) && (d.need2 < 0 || s.has[d.need2]); }
}  // namespace ahead
std::vector<Aim> Reachable(const State& s) {
	using namespace ahead; 	std::vector<Aim> v; const double cuts = Cuts(s);
	if (WaysReady) for (int b = 0; b < NBenches; b++) if (Open_(s, b) && !s.way[b]) v.push_back({AimKind::Tool, Benches[b].name, std::string(Benches[b].way[0].name) + " or " + Low(Benches[b].way[1].name) + ". It takes one, and the first is free.", "", 1, 0, true, 6, b});
	for (int i = 0; i < NUnlocks; i++) if (Allows(s, U(i))) {
		const auto& d = Unlocks[i]; Need n; n.Add(s.cash, d.credits, (d.credits - s.cash) / Net(s), Thousands(d.credits - s.cash) + " cr"); if (d.parts > 0) { const double have = s.store[int(d.part)]; n.Add(have, d.parts, Loads(s, d.part, d.parts - have), Of(d.part, d.parts - have)); }
		if (d.rank > 0) { const double want = 8. * d.rank * d.rank, have = s.know[int(d.rock)], each = std::max(s.book.learn[int(d.rock)], cuts * .3) * 2; const double k = std::ceil((want - have) / 2 - 1e-9); n.Add(have, want, (want - have) / each, Count_(std::max(1., k)) + " clean split" + (k > 1 ? "s" : "") + " in " + Low(Rocks[int(d.rock)].name) + " rock"); }
		v.push_back(n.Out({d.branch == Branch::Ship || d.branch == Branch::Automation || (d.branch == Branch::Fleet && i != int(U::Works) && i != int(U::Depots) && i != int(U::Specialist)) ? AimKind::Tool : AimKind::Thing, d.name, d.what, "", 0, 0, false, 1, i}));
	}
	if (s.phase < NPhases) { const auto& p = Phases[s.phase]; Need n; Goods(s, n, p.need, s.given); const bool out = s.phase + 1 < NZones; v.push_back(n.Out({out ? AimKind::Place : AimKind::Thing, out ? Zones[s.phase + 1].name : p.name, out ? std::string(p.name) + ". " + Zones[s.phase + 1].what : p.what, "", 0, 0, false, 2, s.phase})); }
	if (s.phase > 0 && s.sails < NSails) { Need n; Goods(s, n, SailNeed(s.sails), s.sailGiven); v.push_back(n.Out({AimKind::Thing, "Lead sail " + std::to_string(s.sails + 1), "One more light in Section 19, and " + Thousands(SailReward(s)) + " cr.", "", 0, 0, false, 3, s.sails})); }
	if (Has(s, U::Works)) for (int w = 0; w < NWorks; w++) if (const int k = s.works[w].stage; k < NStages) { Need n; Goods(s, n, Works_[w].stages[k].need, s.works[w].given); std::string g = Works_[w].gives; if (g.compare(0, 12, "Each stage: ") == 0) { g = g.substr(12); g[0] = char(std::toupper(g[0])); } v.push_back(n.Out({AimKind::Thing, std::string(Works_[w].name) + ", " + Low(Works_[w].stages[k].name), g, "", 0, 0, false, 4, w})); }
	for (int i = 0; i < NNamed; i++) if (s.heardOf[i] && s.best[i] < Named[i].target && Named[i].zone <= s.phase && (Rocks[int(Named[i].rock)].spin <= 0 || Has(s, U::SpinMatch))) {
		const auto& d = Named[i]; char b[96]; std::snprintf(b, 96, s.best[i] > 0 ? "The mark is %g%s%s. Your best is %.0f" : "The mark is %g%s%s", d.target, d.measure <= Measure::Vein ? "" : " ", MeasureNames[int(d.measure)], s.best[i]); v.push_back({AimKind::Rock, d.name, std::string(b) + ".", "one good try", std::min(.99, s.best[i] / d.target), (s.best[i] <= 0 ? 4 : s.best[i] > d.target * .8 ? 2 : 9) + i * .01 + 2 * (d.twist == Twist::Narrow || d.twist == Twist::OneChance || d.twist == Twist::SmallHands), false, 5, i});
	}
	for (int i = 0; i < NDeeds; i++) if (double a, w; !s.deeds[i] && Counted(s, i, a, w)) {
		double each = 0; const double miss = w - a; std::string left = Count_(miss) + " more"; AimKind kind = AimKind::Record;
		switch (Deed(i)) {
		case Deed::Forty: case Deed::Hundred: case Deed::Thousand: case Deed::FiveThousand: each = cuts; break; case Deed::TenRow: case Deed::QuarterRow: case Deed::HundredRow: each = cuts * .8; left = Count_(miss) + " more without a burst"; break;
		case Deed::AllKinds: if (!Has(s, U::SpinMatch) || s.phase < 1) continue; each = .5; break; case Deed::TenOrders: case Deed::HundredOrders: each = .7; break; case Deed::NoTow: each = 1; break; case Deed::SixNames: case Deed::TwelveNames: case Deed::AllNames: if (Beaten(s) < 1) continue; kind = AimKind::Rock; each = .12; break;
		case Deed::Drawer: each = .1; break; case Deed::OneOfEach: if (s.phase < 3) continue; each = .15; break; case Deed::KnowOne: { double k = 0; int r = 0; for (int q = 0; q < NRocks; q++) if (s.know[q] > k) { k = s.know[q]; r = q; } each = 1 / std::max(1e-3, (800 - k) / 2 / std::max(1., s.book.learn[r])) * miss; left = Count_(std::ceil((800 - k) / 2)) + " clean splits in " + Low(Rocks[r].name) + " rock"; break; }
		case Deed::KnowAll: { double k = 0; for (int q = 0; q < NRocks; q++) k += std::max(0., 200 - s.know[q]) / 2; if (a < 2) continue; each = miss * cuts / std::max(1., k); break; } case Deed::Section: case Deed::HalfSection: case Deed::TwelveSails: if (s.phase < 1) continue; kind = AimKind::Thing; each = miss / std::max(1., [&] { double t = 0; for (int k = s.sails; k < int(w); k++) t += SailReward(k) / SailPay; return t * 1.3 / Worth(s); }()); break;
		case Deed::OneWork: case Deed::AllWorks: { if (!Has(s, U::Works)) continue; kind = AimKind::Thing; double t = 0, least = 1e18; for (int p = 0; p < NWorks; p++) { double o = 0; for (int k = s.works[p].stage; k < NStages; k++) o += WorkReward(p, k) / WorkPay; t += o; least = std::min(least, o); } each = miss / std::max(1., (Deed(i) == Deed::OneWork ? least : t) * 1.3 / Worth(s)); break; }
		case Deed::Slabs: if (!s.slabs) continue; each = cuts * .5; break; case Deed::TenThousand: if (a < 1000) continue; each = HoldCap(s) * .9; break; case Deed::Surveys: if (!Owns(s, 3)) continue; each = 4; break; default: continue; }
		std::string g = Deeds[i].text; g += std::string(" ") + LeavesNames[int(Deeds[i].leaves)] + "."; if (WaysReady) for (int b = 0; b < NBenches; b++) if (int(Benches[b].opens) == i) g = "Opens a choice for the ship: " + Low(Benches[b].way[0].name) + " or " + Low(Benches[b].way[1].name) + "."; v.push_back({kind, Deeds[i].name, g, left, a / w, miss / std::max(1e-3, each), false, kind == AimKind::Rock ? 5 : 0, i});
	}
	if (s.phase >= NPhases - 1 && Unlocks[int(U::Works)].playable && !Has(s, U::Works) && !Allows(s, U::Works)) { std::array<bool, NUnlocks> want{}; Chain(s, int(U::Works), want); int k = 0; std::string t; for (int i = 0; i < NUnlocks; i++) if (want[i] && i != int(U::Works)) { if (t.empty() && Allows(s, U(i))) t = Low(Unlocks[i].name); k++; } v.push_back({AimKind::Thing, "The Works", "Five projects that change what the yard can do, one stage at a time.", std::to_string(k) + " step" + (k > 1 ? "s" : "") + " in the workshop before it, the next is " + t, 1. / (k + 1.5), std::max(0., Cost(want) - s.cash) / Net(s), false, 1, int(U::Works)}); }
	if (s.lien > 0) v.push_back({AimKind::Record, Deeds[int(Deed::Debt)].name, "A fifth of every sale stops going out of the door.", Thousands(s.lien) + " cr", 1 - s.lien / LienStart, s.lien / (LienShare * Worth(s)), false, 0, int(Deed::Debt)});
	std::stable_sort(v.begin(), v.end(), [](const Aim& a, const Aim& b) { return a.loads < b.loads; }); return v;
}
Aims Ahead(const std::vector<Aim>& v) {
	Aims a; const Aim *far = nullptr, *mid = nullptr, *nigh = nullptr; auto by = [&](auto rank) { const Aim* best = nullptr; double top = 0; for (auto& g : v) if (&g != far && &g != mid && &g != nigh) if (const double k = rank(g); k > top) { top = k; best = &g; } return best; }; auto free = [&](const Aim& g) { return (!far || g.kind != far->kind) && (!mid || g.kind != mid->kind) && (!nigh || g.kind != nigh->kind); };
	// far: the next region, then the first segment of the Mirror, then the Works, then every named rock, then the section. It moves only when it is done
	far = by([](const Aim& g) { return g.kind == AimKind::Place ? 9. : g.page == 2 ? 8. : g.page == 1 && g.row == int(U::Works) ? 7. : g.kind == AimKind::Rock && g.name == Deeds[int(Deed::AllNames)].name ? 6. : g.name == Deeds[int(Deed::Section)].name ? 5. : g.name == Deeds[int(Deed::FiveThousand)].name ? 4. : g.ready ? 0. : 1e-3 * (1 + g.loads); });
	// a choice that is waiting comes first
	nigh = by([&](const Aim& g) { return g.page == 6 && free(g) ? 1. : 0.; });
	// near: the least that is still missing. Chosen before the middle one, or the middle would take the only kind with anything close in it
	if (!nigh) nigh = by([&](const Aim& g) { return g.ready || !free(g) ? 0. : 1 / (.01 + g.loads); });
	// middle: tonight. Something about eight loads off; a ship or a stage of the Works before a rock, a rock before a count
	mid = by([&](const Aim& g) { if (g.ready || !free(g)) return 0.; const bool big = g.page == 4 || (g.page == 1 && Unlocks[g.row].credits >= 40000) || (g.page == 1 && Unlocks[g.row].branch == Branch::Fleet); return 1 / (.3 + std::abs(std::log(std::max(.2, g.loads) / 8)) + (big ? 0 : g.page == 5 ? .5 : g.kind == AimKind::Record ? 1 : .8)); });
	if (!nigh) nigh = by([&](const Aim& g) { return free(g) ? 1. : .5; }); if (!mid) mid = by([&](const Aim& g) { return free(g) ? 1. : .5; });
	if (far) a.far = *far; if (nigh) a.near = *nigh; if (mid) a.middle = *mid; return a;
}
Aims Ahead(const State& s) { return Ahead(Reachable(s)); }
std::string OneMore(const State& s) {
	using namespace ahead; 	if (s.book.trips < 1) return ""; State t = s; t.news.clear(); double left = std::max(0., StoreCap(s) - Stored(s)), all = 0; for (double x : s.book.haul) all += x; const double fit = all > left ? left / all : 1; for (int i = 0; i < NRaw; i++) t.store[i] += s.book.haul[i] * fit; for (int i = 0; i < NRocks; i++) t.know[i] += 2 * std::floor(s.book.learn[i]);
	std::string best; double top = 0; auto say = [&](double weight, const std::string& x) { if (weight > top) { top = weight; best = x; } };
	for (int i = 0; i < NUnlocks; i++) { const auto& d = Unlocks[i]; if (!Allows(s, U(i)) || !CanUnlock(s, U(i)) || Rank(t, d.rock) < d.rank || t.store[int(d.part)] < d.parts) continue; State q = t; for (int k = 1; k < NRaw; k++) { const double keep = k == int(d.part) ? d.parts : 0, n = std::min(s.book.haul[k] * fit, q.store[k] - keep); if (n > 0) Sell(q, Item(k), n); } if (!CanUnlock(q, U(i))) say(d.credits, "One more load buys " + Title(U(i)) + "."); }
	auto need = [&](const std::array<Stack, 4>& want, const std::array<double, 4>& given) { bool was = true, now = true; for (int k = 0; k < 4; k++) if (want[k].n > 0) { const double m = want[k].n - given[k] - 1e-6; was &= s.store[int(want[k].item)] >= m; now &= t.store[int(want[k].item)] >= m; } return now && !was; };
	if (s.phase < NPhases && need(Phases[s.phase].need, s.given)) say(1e7, std::string("One more load finishes the ") + Low(Phases[s.phase].name) + "."); if (s.phase > 0 && s.sails < NSails && need(SailNeed(s.sails), s.sailGiven)) say(SailReward(s) * .5, "One more load finishes lead sail " + std::to_string(s.sails + 1) + ".");
	if (Has(s, U::Works)) for (int w = 0; w < NWorks; w++) if (const int k = s.works[w].stage; k < NStages && need(Works_[w].stages[k].need, s.works[w].given)) say(WorkReward(w, k), std::string("One more load has everything for the ") + Works_[w].name + ", " + Low(Works_[w].stages[k].name) + ".");
	const double cuts = Cuts(s); for (Deed m : {Deed::Forty, Deed::Hundred, Deed::Thousand, Deed::FiveThousand}) if (double a, w; !s.deeds[int(m)] && Counted(s, int(m), a, w) && w - a <= cuts * .9) say(w * 60, Count_(w - a) + " more clean splits make " + (m == Deed::Forty ? "forty." : m == Deed::Hundred ? "a hundred." : m == Deed::Thousand ? "a thousand." : "five thousand."));
	if (s.lien > 0 && s.lien < LienShare * Worth(s) * .9) say(1e6, "One more load clears what Gunnel owed.");
	if (best.empty()) for (int r = 0; r < NRocks; r++) if (const int k = Rank(s, Rock(r)); k < 10 && Rank(t, Rock(r)) > k) { best = "One more load teaches you the next thing about " + Low(Rocks[r].name) + (r == int(Rock::Rubble) ? "s." : " rock."); break; }
	return best;
}
std::vector<Made_> SinceDock(const State& s) {
	using namespace ahead; 	std::vector<Made_> v; for (int i = NDeeds - 1; i >= 0; i--) if (s.deeds[i] && s.deedAt[i] >= 0 && s.deedAt[i] >= s.book.from) v.push_back({Made_::Deed_, i, Deeds[i].name, Deeds[i].text, LeavesNames[int(Deeds[i].leaves)]});
	if (s.slip.shown) { for (int i = NRaw - 1; i > 0; i--) if (s.slip.first[i] && Items[i].tier > Tier::Common) v.push_back({Made_::First, i, std::string("First ") + Low(Items[i].name), Items[i].note, ""}); if (s.slip.best) v.push_back({Made_::Load, 0, "Your best load yet", Thousands(s.slip.worth) + " cr at the market.", ""}); if (s.slip.rowBest) v.push_back({Made_::Row, s.book.row, "Your longest row yet", std::to_string(s.book.row) + " clean splits, no burst between them.", ""}); }
	for (int r = 0; r < NRocks; r++) if (const int k = Rank(s, Rock(r)); k > s.book.rank[r]) { char b[120]; std::snprintf(b, 120, "The marks are %d%% wider than when you started, and your knocks read closer.", 4 * k); v.push_back({Made_::Rank, r, std::string(Rocks[r].name) + ", rank " + std::to_string(k), b, ""}); }
	return v;
}
}  // namespace ob
