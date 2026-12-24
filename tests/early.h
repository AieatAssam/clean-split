// A new player who takes the nearest rock with anything left, cuts it with four knocks, keeps the iron he needs and sells the rest. Counts sorties until Smelting is owned.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <vector>
using namespace ob;
struct Early { int sorties = 0; double hours = 0, iron = 0, firstIron = 0; int cashAt = -1, ironAt = -1; };
inline Early Play(uint32_t seed, bool chart) {  // chart: heads for a charted metal-rich rock when there is one
	State s; s.rng = seed; s.sites.clear(); s.wrecks.clear(); MakeField(s, 0); Early e; const auto& u = Unlocks[int(U::Smelting)];
	while (!Has(s, U::Smelting) && e.sorties < 60) { e.sorties++; Refresh(s); int pick = -1; double bd = 1e18; for (int i = 0; i < int(s.sites.size()); i++) { auto& t = s.sites[i]; if (t.tonnes < 4 || Rocks[int(t.rock)].spin > 0 || t.zone) continue; double d = Dist(t); if (chart && e.sorties > 1 && t.saved && t.rock == Rock::Metal) d = 0; if (d < bd) { bd = d; pick = i; } } if (pick < 0) break;
		double sec = 60 + Dist(s.sites[pick]) / 35; Burn(s, 140); auto& a = s.sites[pick]; const double was = s.store[2]; while (a.tonnes >= 1 && Load(s) < HoldCap(s) * .94 && Margin(s, 140) > .08) { auto c = Begin(s, a.rock, a.heard); for (int k = a.heard; k < 4; k++) { Sound(s, c, &a); sec += 6; } while (c.strain < c.est) { if (!Heat(s, c, .25)) { Cool(s, 2, false); sec += 2; } sec += .25; } Cool(s, 12, false); sec += 22; const auto r = Let(s, c); if (r <= Release::Slip) continue; const double q = std::min(a.tonnes, 1.6 + 1.6 * Rand(s)); a.tonnes -= q; Take(s, Assay(s, a, q, r)); Burn(s, 14); }
		if (Margin(s, 140) < 0) Rescue(s); else Burn(s, 140); Dock(s); Refuel(s); Repair(s); Tick(s, sec * 1.5 / 60); e.hours += sec * 1.5 / 3600; if (e.sorties == 1) e.firstIron = s.store[2] - was; for (int i = 1; i < NItems; i++) Sell(s, Item(i), i == 2 ? s.store[2] - u.parts : s.store[i]); if (s.store[0] > 25) Dump(s, Item::Rock, s.store[0] - 22);
		if (!Has(s, U::TrimSaw)) { Unlock(s, U::TrimSaw); continue; }  // job 4 comes first
		if (s.cash >= u.credits && e.cashAt < 0) e.cashAt = e.sorties; if (s.store[2] >= u.parts && e.ironAt < 0) e.ironAt = e.sorties; Unlock(s, U::Smelting); } e.iron = s.mined[2]; return e;
}
inline void Table(const char* name, bool chart) { std::vector<int> n, c, i; std::vector<double> h, f; for (int k = 0; k < 201; k++) { auto e = Play(1000 + k * 77, chart); n.push_back(e.sorties); c.push_back(e.cashAt); i.push_back(e.ironAt < 0 ? 60 : e.ironAt); h.push_back(e.hours); f.push_back(e.firstIron); } for (auto* v : {&n, &c, &i}) std::sort(v->begin(), v->end()); std::sort(h.begin(), h.end()); std::sort(f.begin(), f.end()); printf("%-28s sorties to Smelting: median %d, 9 in 10 within %d, worst %d (cash at %d, iron at %d) %.1f h; first trip iron median %.2f t\n", name, n[100], n[180], n[200], c[100], i[100], h[100], f[100]); }
