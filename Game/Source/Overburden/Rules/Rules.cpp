#include "Rules.h"
#include "Backers.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <sstream>
namespace ob {
State::State() {
	demand.fill(1); deedAt.fill(-1);
	for (auto [m, x, y] : std::initializer_list<std::tuple<M, int, int>>{{M::Hopper, 2, 7}, {M::Conveyor, 4, 7}, {M::Conveyor, 5, 7}, {M::Retort, 5, 8}, {M::Radiator, 5, 10}, {M::Solar, 2, 4}}) yard.push_back({m, x, y, 0});
	yard[3].recipe = 0; Post(*this); MakeField(*this, 0);
}
double Rand(State& s) { s.rng ^= s.rng << 13; s.rng ^= s.rng >> 17; s.rng ^= s.rng << 5; return s.rng / 4294967296.; }
int Rank(const State& s, Rock r) { return std::min(10, int(std::sqrt(s.know[int(r)] / 8))); }  // 8, 32, 72 ... 800 points
// ---------------------------------------------------------------- ship
static int Stage(const State& s, int w) { return s.works[w].stage; }  // 0 Mirror, 1 Tether, 2 Barges, 3 Trojan, 4 Antenna
static double Longer(const State& s) { return 1 + .06 * Stage(s, 3); }  // the Trojan yard lengthens every hull
double HoldCap(const State& s) { return (Hull(s).hold + (s.backer == 3 ? 2 : 0) + 6 * Has(s, U::HoldRacks) + 10 * Has(s, U::DeepRacks)) * Longer(s) * (Fitted(s, 1, 2) ? 17. / 16 : 1) + Has_(s, Perk::Hold); }
double TankCap(const State& s) { return (Hull(s).tank + 2 * Has(s, U::DropTank)) * Longer(s) * (Fitted(s, 1, 2) ? 17. / 16 : 1); }
double FuelPrice(const State& s) { return std::max(100., Water(s).fuel - 80 * Stage(s, 2) - Has_(s, Perk::Fuel)); }
double Load(const State& s) { double t = 0; for (int i = 0; i < NRaw; i++) t += s.hold[i]; return t; }
double Mass(const State& s) { return Hull(s).dry + s.fuel + Load(s); }
double Accel(const State& s) { const auto& h = Hull(s); return h.accel * (h.dry + h.tank) / Mass(s); }
bool Owns(const State& s, int ship) { return ship == 0 || (ship > 0 && ship < NShips && (s.hulls[ship] || Has(s, HullUnlock[ship]))); }
bool Swap(State& s, int ship) {
	if (ship < 0 || ship >= NShips || ship == s.ship || !Owns(s, ship) || Load(s) > .001) return false; const double full = s.fuel / TankCap(s), had = s.fuel; const bool small = ship < 2 && s.ship < 2; s.ship = ship; s.fuel = small ? std::min(1., full) * TankCap(s) : std::min(had, TankCap(s)); s.toolHeat = 0; return true;
}
double BurnFuel(const State& s, double dv) { return Mass(s) * (1 - std::exp(-dv / ExhaustV)) * (Fitted(s, 2, 2) ? .9375 : 1); }
double Dump(State& s, Item i, double n) { n = std::min(n, s.store[int(i)]); s.store[int(i)] -= n; s.wake += n * .03; return n; }  // dumped rock is debris, and debris draws trouble
double Margin(const State& s, double dv) { return (s.fuel - BurnFuel(s, dv)) / TankCap(s); }
void Burn(State& s, double dv) { if (s.book.home) { s.book.home = false; s.book.from = s.hours; for (int i = 0; i < NRocks; i++) s.book.rank[i] = Rank(s, Rock(i)); } s.fuel = std::max(0., s.fuel - BurnFuel(s, dv)); }
double PaidRefuel(State& s) {
    if (s.fuel >= TankCap(s)) return 0;
	double need = TankCap(s) - s.fuel, own = std::min(need, std::max(0., s.store[int(Item::Propellant)] - s.keep[int(Item::Propellant)])); s.store[int(Item::Propellant)] -= own; s.fuel += own; need -= own;
	double can = std::min(need, std::max(0., s.cash) / FuelPrice(s)); s.cash -= can * FuelPrice(s); s.fuel += can; need -= can;  // dock price is subsidised for pilots; it cannot be resold
    return own;
}
double Refuel(State& s) {
    const double own = PaidRefuel(s);
	const double floorFuel = s.ship ? TankCap(s) * .4 : 4;
 s.receivedAid |= s.fuel + 1e-8 < floorFuel;
 s.fuel = std::max(s.fuel, floorFuel);  // the cooperative always gives enough for a short trip. Four tonnes would not take a bigger ship anywhere
	return own;
}
void Rescue(State& s) { if (!s.sampleDelivered) s.sampleMark = 0; if (!s.split && s.backer != 2) s.cash -= std::max(0., s.cash) * (!s.phase && s.bargains[2] == 1 ? .20 : RescueShare); for (int i = 0; i < NRaw; i++) s.hold[i] = 0; s.vapour = 0; s.fuel = std::max(s.fuel, 1.); s.hull = std::max(s.hull, .4); s.rescues++; s.hours += 6; s.out.towed = true; }
double Repair(State& s) {
 if (s.hull < 1 && s.freeRepairs) { --s.freeRepairs; s.hull = 1; return 0; }
 double c = (1 - s.hull) * (s.backer == 1 ? 3000 : 4000), p = std::min(c, std::max(0., s.cash)); s.cash -= p; s.hull = c > 0 ? std::max(.6, s.hull + (1 - s.hull) * p / c) : 1; return p; }
static void Fresh(State& s) { s.calmAt = s.hours; }
static void Note(State& s, Deed m) { const int i = int(m); if (!s.deeds[i]) { s.deeds[i] = true; s.deedAt[i] = s.hours; } }
double StreakBonus(const State& s) { return std::min(StreakMost, StreakStep * std::max(0, s.streak - 1)); }
double Dock(State& s, bool haul) {
	double room = std::max(0., StoreCap(s) - Stored(s)), all = Load(s), f = all > 0 ? std::min(1., room / all) : 0, moved = all * f;
	for (int i = 0; i < NRaw; i++) { if (s.hold[i] > 0 && !s.found[i]) { s.found[i] = s.out.first[i] = true; if (Items[i].tier > Tier::Common) Fresh(s); if (Items[i].tier > Tier::Common) s.news.push_back({std::string("First ") + Items[i].name + " landed", s.hours}); } double q = s.hold[i] * f; s.out.ore[i] += q; s.out.worth += q * Items[i].price * s.demand[i]; s.store[i] += q; s.hold[i] -= q; }
	// The player can hand over a specimen even when bulk storage is full.
 if (s.sampleMark && (!haul || moved > 0)) s.sampleDelivered = true;
 s.out.tonnes += moved; if (!haul) {
		auto& b = s.book; auto& o = s.out; if (o.towed) b.dry = 0;
		if (o.tonnes > .05 || o.cuts) {
			if (!o.towed) { b.dry++; const double k = b.trips++ ? .3 : 1; b.usual += (o.worth - b.usual) * k; for (int i = 0; i < NRaw; i++) b.haul[i] += (o.ore[i] - b.haul[i]) * k; for (int i = 0; i < NRocks; i++) b.learn[i] += (o.kinds[i] - b.learn[i]) * k; o.best = b.trips > 4 && o.worth > b.load; b.load = std::max(b.load, o.worth); }
			if (!o.towed && o.cuts >= 6 && o.clean == o.cuts) { Note(s, Deed::Flawless); if (o.zone >= 2 && o.zone < NZones) Note(s, o.zone == 2 ? Deed::ShadeShift : Deed::DeepShift); }
			s.slip = o; s.slip.shown = true;
		}
		s.out = Slip(); b.home = true; WriteUp(s); Dayturn(s);
	}
	if (s.vapour > 0) { double v = std::min(s.vapour, std::max(0., StoreCap(s) - Stored(s)) / VapourYield); s.vapour -= v; s.store[int(Item::Propellant)] += v * VapourYield; s.made[int(Item::Propellant)] += v * VapourYield; }
	return moved;
}
bool Use(State& s, Item i) {
	if (s.store[int(i)] < 1) return false;
	if (i == Item::Coolant) s.toolHeat = 0; else if (i == Item::Patch) s.hull = std::min(1., s.hull + .35); else if (i == Item::Foam) s.foam = 60; else if (i != Item::Relief && i != Item::Kick && i != Item::Round) return false;
	s.store[int(i)] -= 1; return true;
}
// ---------------------------------------------------------------- cracking
Crack Begin(State& s, Rock r, int heard) {
	const auto& d = Rocks[int(r)]; Crack c{r}; double mid = d.centre + (Rand(s) - .5) * d.spread * 1.2, half = d.half * (1 + .04 * Rank(s, r)) * (Has(s, U::DiamondHead) ? 1.5 : 1) * (Fitted(s, 0, 1) ? 7. / 6 : Fitted(s, 0, 2) ? .95 : 1);
	c.lo = std::max(.2, mid - half); c.hi = std::min(.97, mid + half); c.err = d.spread * (1 - .04 * Rank(s, r)) * (1 - Has_(s, Perk::Ear)) * std::pow(.7, std::min(heard, 5)); c.est = std::clamp((c.lo + c.hi) / 2 + (Rand(s) * 2 - 1) * c.err, .2, .95); if (s.ship == 1) { c.twin = true; c.pace = 1.35 + .4 * Rand(s); }
	if (s.ship == int(Hull_::Auk) && r == Rock::Monolith) { c.wedged = true; for (double& b : c.bite) b = .7 + .6 * Rand(s); }  // the grain takes each wedge at its own speed
	return c;
}
Crack Begin(State& s, const Site& t) {  // a named rock breaks one rule
	const Twist w = t.named >= 0 && t.named < NNamed ? Named[t.named].twist : Twist::Plain; Crack c = Begin(s, t.rock, w == Twist::Deaf ? 0 : t.heard); c.twist = w; const double mid = (c.lo + c.hi) / 2;
	if (w == Twist::Narrow || w == Twist::OneChance || w == Twist::SmallHands) { const double h = (c.hi - c.lo) / 2 * (w == Twist::Narrow ? .5 : TightRoom); c.lo = mid - h; c.hi = mid + h; } if (const int run = s.attempt.named == t.named ? s.attempt.run : 0; w == Twist::Closing) { const double h = (c.hi - c.lo) / 2 * std::max(.45, std::pow(.94, run)); c.lo = mid - h; c.hi = mid + h; } else if (w == Twist::Slowing) c.slow = 1 + .12 * std::min(run, 20); if (w == Twist::Drifting) c.drift = Rand(s) * 6.28; if (w == Twist::Liar && t.heard < 4) { c.lie = Rand(s) < .5 ? .13 : -.13; c.est = std::clamp(mid + c.lie, .2, .95); } return c;
}
// Keep the lesson and named challenges on their authored rules. In ordinary
// seams the final centimetres run faster as the remaining material lets go.
Crack BeginCut(State& s, const Site& site, int job) {
    Crack c = Begin(s, site);
    if (job < 0 || site.named >= 0) return c;
    const auto& d = Rocks[int(c.rock)];
    const double mid = (c.lo + c.hi) * .5;
    const double skill = std::clamp((c.hi - c.lo) / (2 * d.half), .8, 1.55);
    const double progress = std::clamp(job / 8., 0., 1.);
    const double grain = std::clamp(.5 + (mid - d.centre) / (1.2 * d.spread), 0., 1.);
    // Twin arms need time to match and the five wedges have a separate balance test.
    const bool paired = c.twin || c.wedged;
    c.surge = paired ? 0. : .40 + .45 * grain + .25 * progress;
    const double rate = (.7 + .6 * mid) * (1 + c.surge) / d.hardness;
    const double seconds = .45 - progress * (.025 + .055 * grain);
    const double lens = c.rock == Rock::Metal && Has(s,U::LongLens) ? 1.33 : 1.;
    const double half = paired ? d.half * (.75 - .2 * progress)
        : .5 * seconds * rate * lens / std::min(1.,skill);
    c.hi = std::min(.97, mid + half * skill);
    c.lo = paired ? mid - half * skill : c.hi - 2 * half * skill;
    // Repeated surveys remove uncertainty about the location, never the timing.
    if (site.heard >= 3) { c.est = (c.lo + c.hi) * .5; c.err = 0; }
    return c;
}
const char* CanCut(const State& s, const Site& t) {
	if (t.named < 0 || t.named >= NNamed) return nullptr; if (Named[t.named].twist == Twist::SmallHands && s.ship) return "Only the Wren fits in there"; if (s.attempt.named != t.named) return "Pick this rock on the chart to try it"; return s.attempt.over ? "That try is over. Start another from the chart" : nullptr;
}
bool Idle(State&, Crack& c, double dt) {
	if (c.twist == Twist::Creeping && c.strain > .05) { const double d = dt * .02; c.strain += d; if (c.twin) c.strain2 += d; if (c.wedged) for (double& w : c.wedge) w += d; } if (c.twist == Twist::Leaking) { const double k = std::exp(-dt * .25); c.strain *= k; c.strain2 *= k; for (double& w : c.wedge) w *= k; }
	return std::max(c.strain, c.strain2) >= .985;
}
void NextWedge(Crack& c, int step) { if (!c.wedged) return; c.at = ((c.at + step) % NWedges + NWedges) % NWedges; c.shift = WedgeShift; }
int LowWedge(const Crack& c) { return int(std::min_element(c.wedge.begin(), c.wedge.end()) - c.wedge.begin()); }
double Uneven(const Crack& c) { return c.wedged ? *std::max_element(c.wedge.begin(), c.wedge.end()) - *std::min_element(c.wedge.begin(), c.wedge.end()) : 0; }
double PieceSize(const Crack& c) { return !c.slab ? 1 : c.wedged ? BlockSize : SlabSize; }
double Vent(const State& s, Rock r) { return Rocks[int(r)].vent * (s.foam > 0 ? .15 : 1.) * (s.ship == int(Hull_::Pelican) ? .25 : r == Rock::Icy && Has(s, U::ColdBeam) ? 0 : 1); }
double Bag(State& s, Crack& c, Site& t, double dt) {
	if (s.ship != int(Hull_::Pelican) || Rocks[int(c.rock)].vent <= 0 || t.named >= 0) return 0;
	const double v = std::max(0., std::min({BagRate * (s.foam > 0 ? 1.5 : 1.) * Rocks[int(c.rock)].vent * c.strain * c.strain * dt, BagCap - s.vapour - c.bag, t.tonnes})); c.bag += v; t.tonnes -= v; return v;
}
int NextSupply(const State& s, int current) {
    for (int n = 1; n <= 6; ++n) {
        const int i = (current + n) % 6;
        if (s.store[int(Supplies[i])] >= 1) return i;
    }
    return -1;
}

bool ApplySupply(State& s, Item item, Crack* c, Site* site) {
    if (item == Item::Relief && (!c || c->relief)) return false;
    if (item == Item::Round && (!c || !site || c->twist == Twist::Deaf)) return false;
    const bool chill = c && c->strain >= CryoThreshold && s.toolHeat < .9;
    if (!Use(s, item)) return false;
    if (item == Item::Relief) c->relief = true;
    if (item == Item::Coolant && chill) c->prime = Prime::Cryo;
    if (item == Item::Round) {
        if (site->heard >= 2) c->prime = Prime::Resonant;
        Sound(s, *c, site, 2);
    }
    return true;
}

// Recover an extra ordinary piece from the same face, even if there is no
// neighbouring face for the second beam. Never multiply an entire Auk block.
double CutTonnes(double piece, double size, double remaining, CutBonus bonus) {
    return std::min(remaining, piece * (size + (bonus == CutBonus::ExtraPiece ? 1 : 0)));
}

double SoundReach(const State& s) { return s.ship == int(Hull_::Tern) ? 900 : 90; }
void Sound(State& s, Crack& c, Site* site, int points) {
	points *= (Has(s, U::FourPoint) ? 2 : 1) * (s.ship == int(Hull_::Tern) ? 2 : 1); double mid = (c.lo + c.hi) / 2;
	for (int i = 0; i < points; i++) { c.soundings++; if (c.twist == Twist::Deaf) continue; c.err *= .62; c.est = mid + std::clamp(c.est - mid, -c.err, c.err) * (.5 + .5 * Rand(s)); }
	if (c.surge > 0 && (c.soundings >= 2 || (site && site->heard + points >= 3))) {
        c.est = mid;
        c.err = 0;
    }
	if (c.twist == Twist::Liar && (site ? site->heard + points : c.soundings) < 4) c.est = std::clamp(mid + (c.lie != 0 ? c.lie : .13), .2, .95);
	if (site) site->heard += points; s.know[int(c.rock)] += .1 * std::max(0, 5 - c.soundings);
}
std::string Echo(const State& s, const Site& t) {
	if (t.mark && t.heard >= 4 && t.mark != 11) return t.mark == 6 ? "Hollow" : "Solid ice"; if (t.mark && t.heard > 0 && t.mark != 11) return "Odd echo";
	if (t.saved && t.zone > 0 && t.vein != Item::Rock && t.left > 0 && t.heard < 4 && t.named < 0 && !t.mark && Has(s, U::Fabrication))
  return std::string(Items[int(t.vein)].name) + ". Sound four times for tonnage.";
 int h = t.heard; if (h < 1) return Has(s, U::DeepEar) && t.vein != Item::Rock ? std::string(TierNames[int(Items[int(t.vein)].tier)]) + " echo" : "Not sounded"; if (t.vein == Item::Rock || t.left <= 0) return h < 2 ? "Faint echo" : "No vein";
	if (h < 2) return "Faint echo"; auto tier = std::string(TierNames[int(Items[int(t.vein)].tier)]); if (h < 4) return tier + " vein"; char b[96]; std::snprintf(b, 96, "%s, about %.2g t", Items[int(t.vein)].name, t.left); return b;
}
bool Heat(State& s, Crack& c, double dt, double focus) {
	const auto& d = Rocks[int(c.rock)]; if (s.toolHeat >= 1) return false; const double hot = c.twist == Twist::Hot ? 2.5 : 1; focus *= Fitted(s, 0, 1) ? .95 : Fitted(s, 0, 2) ? 1.25 : 1; focus /= c.slow; if (c.prime == Prime::Cryo) focus /= CryoHardness;
	if (c.twist == Twist::Drifting) { const double m = .05 * (std::sin((c.drift + dt) * .9) - std::sin(c.drift * .9)); c.drift += dt; c.lo += m; c.hi += m; }
	if (c.wedged) {
		const double wait = std::min(c.shift, dt); c.shift -= wait; dt -= wait; c.wedge[c.at] += dt / d.hardness * WedgeRate * focus * c.bite[c.at]; s.toolHeat = std::min(1., s.toolHeat + dt * .015 * hot);
		c.strain = 0; for (double w : c.wedge) c.strain += w / NWedges; if (Uneven(c) >= WedgeBurst + (c.relief ? .06 : 0)) c.strain = 1; return true;
	}
	double k = c.rock == Rock::Metal && Has(s, U::LongLens) ? 1.33 : 1; if (c.surge > 0) {
        // The needle accelerates smoothly before the marks. Integrate short steps
        // so the same release wins at low and high frame rates.
        const int steps = std::clamp(int(std::ceil(dt * 120)), 1, 120);
        for (int i = 0; i < steps; ++i) {
            const double x = std::clamp(1 + (c.strain - c.lo) / .16, 0., 1.);
            // Shorten the initial hold on dense rock. The boost fades out
            // before the needle accelerates into the release window.
            const bool dense = c.rock == Rock::Metal || c.rock == Rock::Monolith;
            const double lead = dense ? std::clamp((c.lo - c.strain - .20) / .15,0.,1.) : 0.;
            const double speed = 1 + .6 * lead + c.surge * x * x * (3 - 2 * x);
            c.strain += dt / steps / d.hardness * k * focus * (.7 + .6 * c.strain) * speed;
        }
    } else c.strain += dt / d.hardness * k * focus * (.7 + .6 * c.strain); if (c.twin) { if (c.rest) c.strain2 = std::max(0., c.strain2 - dt * RestLoss); else c.strain2 += dt / d.hardness * k * focus * c.pace * (.7 + .6 * c.strain2); } s.toolHeat = std::min(1., s.toolHeat + dt * .045 * d.heat * hot); return true;
}
void Cool(State& s, double dt, bool cutting) { const double k = cutting ? .3 * Has(s, U::ColdRunning) : 1; s.toolHeat = std::max(0., s.toolHeat - dt * .05 * k * (Has(s, U::HeatVanes) ? 2 : 1) * (Fitted(s, 2, 1) ? 1.5 : 1) * (1 + Has_(s, Perk::Cool))); s.foam = std::max(0., s.foam - dt); }
void Window(const Crack& c, double& lo, double& hi) { if (c.surge > 0 && !c.relief && c.err == 0) { lo = c.lo; hi = c.hi; return; } double w = c.err + (c.surge > 0 ? (c.hi - c.lo) * .5 : Rocks[int(c.rock)].half * .5) + (c.relief ? .06 : 0); lo = std::max(0., c.est - w); hi = std::min(1., c.est + w); }
static void Counting(State& s, int rock, int zone, bool clean) {  // what somebody asked for, one split at a time. Let knows the rock, Assay the region
	Job w; if (!Working(s, w) || w.have >= w.want) return; double& h = s.ask.row < 0 ? s.caller.have : s.ask.have;
	if (zone >= 0) { h += clean && w.task == LifeTask::There && zone == w.what; return; } if (w.task == LifeTask::Clean) h += clean && (w.what < 0 || w.what == rock); if (w.task == LifeTask::Row) h = clean ? h + 1 : 0;
}
Release Let(State& s, Crack& c) {
    c.bonus = CutBonus::None;
	double w = c.relief ? .06 : 0, a, b; Window(c, a, b); c.slab = false; if (c.twin) { const double x = c.strain, y = c.strain2, lo = c.lo - w, hi = c.hi + w; const bool over = x > hi || y > hi, inx = x >= lo && x <= hi, iny = y >= lo && y <= hi; c.slab = inx && iny; c.strain = over ? std::max(x, y) : inx ? x : iny ? y : std::max(x, y); if (c.strain >= lo) c.strain2 = 0; else c.strain2 *= .4; }  // both in: a slab. One in: a piece. Either past the marks: a burst
	if (c.wedged && Uneven(c) >= WedgeBurst + w) c.strain = 1; const double bag = c.bag;
	 if (c.strain < std::min(a, c.lo - w) - (c.surge > 0 ? .035 : 0.)) return Release::Nothing; c.last = c.strain; if (c.strain < c.lo - w && c.twist == Twist::Brittle) c.strain = 1; if (c.strain < c.lo - w) { const double half = (c.hi - c.lo) / 2; if (c.surge > 0) { c.est = (c.lo + c.hi) * .5; c.err = 0; } else c.est = std::min(.95, std::max(c.est, c.strain + .03 + half * .3)); c.strain *= .4; for (double& x : c.wedge) x *= .4; return Release::Slip; }  // a slip tells you the split lies higher, and the marks move up
	double& k = s.know[int(c.rock)]; s.cracks++; bool clean = c.strain <= c.hi + w; if (c.wedged) c.slab = clean && Uneven(c) <= LevelSet;
    if (clean && c.prime == Prime::Cryo && (c.relief || (c.twin && c.slab)))
        c.bonus = CutBonus::Spall;
    if (clean && c.prime == Prime::Resonant && c.twist != Twist::Deaf &&
        ((c.wedged && c.slab) || Has(s,U::PairedBeam))) c.bonus = CutBonus::ExtraPiece;
    c.prime = Prime::None;
    c.strain = 0; c.relief = false; c.wedge.fill(0); c.bag = 0; if (clean) s.vapour = std::min(BagCap, s.vapour + bag);  // a burst tears the bag

	s.out.cuts++; if (clean) { s.clean++; s.out.clean++; s.slabs += c.slab; s.streak++; s.out.row = std::max(s.out.row, s.streak); s.out.kinds[int(c.rock)]++; s.book.clean[int(c.rock)]++; if (s.streak > s.book.row) { s.book.row = s.streak; s.out.rowBest = s.streak > 10; } k += 2; Counting(s, int(c.rock), -1, true); WriteUp(s); return Release::Clean; }
	k += .8; s.bursts++; s.streak = 0; Counting(s, int(c.rock), -1, false); if (c.twin) s.toolHeat = 1; return Release::Burst;  // two arms kick back together, and both must cool
}
static void Scored(State&, double tonnes, bool clean); static void Unearth(State&, int zone, int rock);
Piece Assay(State& s, Site& site, double t, Release how, bool* bright, CutBonus bonus) {
	Piece a{}; double sum = 0; s.out.zone = std::min(s.out.zone, site.zone); const auto& d = Rocks[int(site.rock)]; bool clean = how == Release::Clean, shine = clean && Rand(s) < .04; if (bright) *bright = shine; s.bright += shine; double grade = (clean ? 1 + StreakBonus(s) : .4) * GradeYield[int(site.grade)] * (shine ? 1.8 : 1) * (clean && Fitted(s, 3, 2) ? 13. / 12 : 1);
	double& luck = s.luck[int(site.rock)]; double roll = .75 + .5 * Rand(s) + luck; luck = roll < 1 ? luck + .05 : 0;  // each poor piece lifts the next
	const bool block = t > BlockSize * 1.5 && clean;  // only the Auk frees pieces this large
	for (int i = 1; i < 5; i++) { a[i] = d.mix[i] * grade * roll * (.8 + .4 * Rand(s)); sum += a[i]; }
	double k = sum > .92 ? .92 / sum : 1; sum = 0; for (int i = 1; i < 5; i++) { a[i] *= k * t; sum += a[i]; } a[0] = t - sum;
	if (site.left > 0) {  // the vein comes out over several pieces; the finest materials do not survive a burst
		const int v = int(site.vein);
        const bool pays = !(site.named >= 0 && s.attempt.again);
        const double base = std::min({site.left, t * .5, std::max(site.left * (block ? .8 : .45), .02)});
        const double keep = clean ? 1 : Items[v].tier >= Tier::VeryRare ? 0 : Items[v].tier == Tier::Rare ? .5 : .75;
        double q = base * (keep * (block ? BlockVein : 1) * (clean && Fitted(s, 3, 1) ? 12. / 11 : 1));
        if (clean && pays && bonus == CutBonus::Spall) {
            // Limit the combined yield after fittings and block bonuses.
            q = std::min({q * 1.2, site.left, t});
            site.left -= q;
        } else site.left -= base;
        double scale = (t - q) / t; for (double& x : a) x *= scale; a[v] += q; if (!pays) { a[0] += a[v]; a[v] = 0; } if (site.left < .002) site.left = 0; if (site.named >= 0 && site.named == s.attempt.named) s.attempt.kept += q;
	}
	if (site.named >= 0 && site.named == s.attempt.named) Scored(s, t, clean); if (clean) { Counting(s, int(site.rock), site.zone, true); Unearth(s, site.zone, int(site.rock)); }
	return a;
}
double Take(State& s, const Piece& p, bool drone) {
	auto q = p;
    if (Has(s,U::TrimSaw)) {
        // While filling a block order, keep the required stone and trim only surplus.
        const double need = s.queueOrder && s.phase == 1 ? OrderShortfall(s)[0] : 0.;
        q[0] -= .75 * std::clamp(q[0] + s.hold[0] - need,0.,q[0]);
    } if (Fitted(s, 1, 1)) q[0] *= .5; double t = 0; for (double& x : q) { x *= drone ? DroneYield : 1; t += x; }
	double room = std::max(0., HoldCap(s) - Load(s)), took = 0; for (int i = NRaw - 1; i >= 0; i--) { double n = std::min(q[i], room); s.hold[i] += n; s.mined[i] += n; room -= n; took += n; } return t > 0 ? took / t : 0;  // richest first
}
// ---------------------------------------------------------------- yard
void Size(const Machine& m, int& w, int& h) { const auto& d = Machines[int(m.type)]; w = m.turn & 1 ? d.h : d.w; h = m.turn & 1 ? d.w : d.h; }
static bool Touch(const Machine& a, const Machine& b, int gap) { int aw, ah, bw, bh; Size(a, aw, ah); Size(b, bw, bh); int dx = std::max({a.x - (b.x + bw), b.x - (a.x + aw), 0}), dy = std::max({a.y - (b.y + bh), b.y - (a.y + ah), 0}); return gap ? std::max(dx, dy) <= gap : (dx == 0 && dy == 0 && (std::min(a.x + aw, b.x + bw) > std::max(a.x, b.x) || std::min(a.y + ah, b.y + bh) > std::max(a.y, b.y))); }
bool Allowed(const State& s, M m) {
	switch (m) {
	case M::Silo: return Has(s, U::Storage); case M::Electrolyser: return Has(s, U::Electrolysis); case M::Smelter: return Has(s, U::Smelting); case M::GlassFurnace: return Has(s, U::GlassWorks); case M::SinterPress: return Has(s, U::Sintering);
	case M::PolymerReactor: return Has(s, U::Polymers); case M::Separator: return Has(s, U::Separation); case M::Fabricator: return Has(s, U::Fabrication); case M::Assembly: return Has(s, U::Assembling); case M::Hangar: return Has(s, U::CatchDrones);
	case M::MassDriver: return Has(s, U::Launch); case M::AutoCutter: return Has(s, U::CutterRig); case M::Reactor: return Has(s, U::Fission); case M::Net: return Has(s, U::Netting); case M::Wall: return Has(s, U::Bumpers); case M::Fence: return Has(s, U::DustFence); case M::Vault: return Has(s, U::StormVault); case M::Watch: return Has(s, U::WatchPost); case M::Decoy: return Has(s, U::Decoys); default: return true; }
}
const char* CanPlace(const State& s, M m, int x, int y, int turn) {
	Machine n{m, x, y, turn}; int w, h; Size(n, w, h); const auto& d = Machines[int(m)];
	if (!Allowed(s, m)) return "Blueprint not unlocked"; if (x < 0 || y < 0 || x + w > YardW || y + h > YardH) return "Outside the yard";
	for (const auto& o : s.yard) { int ow, oh; Size(o, ow, oh); if (x < o.x + ow && o.x < x + w && y < o.y + oh && o.y < y + h) return "Something is already there"; }
	if (s.cash < d.credits) return "Not enough credits"; if (s.store[int(Item::Frame)] < d.frames) return "Needs more frames"; if (s.store[int(Item::Circuit)] < d.circuits) return "Needs more circuits"; if (s.store[int(Item::Motor)] < d.motors) return "Needs more motors";
	return nullptr;
}
bool Place(State& s, M m, int x, int y, int turn) {
	if (CanPlace(s, m, x, y, turn)) return false; const auto& d = Machines[int(m)]; s.cash -= d.credits; s.store[int(Item::Frame)] -= d.frames; s.store[int(Item::Circuit)] -= d.circuits; s.store[int(Item::Motor)] -= d.motors;
	Machine n{m, x, y, turn}; for (int i = 0; i < int(Recipes.size()); i++) if (Recipes[i].at == m && RecipeAllowed(s, i)) { n.recipe = i; break; } s.yard.push_back(n); return true;
}
void Remove(State& s, int i) {  // full refund: rearranging a factory should never cost you
	if (i < 0 || i >= int(s.yard.size())) return; auto m = s.yard[i]; const auto& d = Machines[int(m.type)]; if (m.has) for (auto q : Recipes[m.recipe].in) s.store[int(q.item)] += q.n;
	s.cash += d.credits * m.health; s.store[int(Item::Frame)] += d.frames; s.store[int(Item::Circuit)] += d.circuits; s.store[int(Item::Motor)] += d.motors; s.yard.erase(s.yard.begin() + i);
}
bool RecipeAllowed(const State& s, int r) {
	if (Recipes[r].alt) return s.drawings[r];
	switch (Recipes[r].out) { case Item::Relief: case Item::Coolant: case Item::Round: return Has(s, U::SupplyRelief); case Item::Kick: case Item::Patch: case Item::Foam: return Has(s, U::SupplyField); default: return true; }
}
bool SetRecipe(State& s, int i, int r) { auto& m = s.yard[i]; if (r < 0 || r >= int(Recipes.size()) || Recipes[r].at != m.type || !RecipeAllowed(s, r)) return false; if (m.has) for (auto q : Recipes[m.recipe].in) s.store[int(q.item)] += q.n; m.recipe = r; m.done = 0; m.has = false; return true; }
double Pace(const State& s, M t) {
 // The dock crew can tend queued batches in person between flights.
 const double shift = s.queueOrder && s.phase < NPhases ? (s.book.home ? 36. : 18.) : 1.;
 const bool specialist = (s.backer == 1 && (t == M::Smelter || t == M::GlassFurnace)) ||
                         (s.backer == 2 && (t == M::Assembly || t == M::Fabricator));
 return shift * (specialist ? 1.25 : 1.) * (s.split ? 1 + CrewSpeed : 1) * (Fitted(s, 5, 2) ? 15. / 14 : 1) * (1 + Has_(s, Perk::Crew) + s.runs[size_t(t)]) * (t == M::Smelter || t == M::GlassFurnace || t == M::SinterPress || t == M::Retort ? 1 + .10 * Stage(s, 0) : 1); }
double StoreCap(const State& s) { double c = 0; for (const auto& m : s.yard) c += Machines[int(m.type)].store; return c + Has_(s, Perk::Store); }
double Stored(const State& s) { double t = 0; for (int i = 0; i < int(Item::Frame); i++) t += s.store[i]; return t; }  // parts sit on racks, bulk fills silos
static bool Near(const State& s, int i, M t, int gap) { for (const auto& o : s.yard) if (o.type == t && o.health > .3 && Touch(s.yard[i], o, gap)) return true; return false; }
static bool Carries(M t) { return t == M::Conveyor || t == M::Hopper || t == M::Silo; }
bool Joins(const State& s, M m, int x, int y, int turn) {
	if (Machines[int(m)].power > 0 || m == M::Hopper || m == M::Radiator || m == M::Net || m == M::Wall || m == M::Decoy || m == M::Fence || m == M::Vault || m == M::Watch) return true;
	int n = int(s.yard.size()); std::vector<char> live(n, 0); std::vector<int> q; for (int i = 0; i < n; i++) if (s.yard[i].type == M::Hopper) { live[i] = 1; q.push_back(i); }
	const Machine me{m, x, y, turn}; for (size_t k = 0; k < q.size(); k++) if (Carries(s.yard[q[k]].type)) { if (Touch(s.yard[q[k]], me, 0)) return true; for (int j = 0; j < n; j++) if (!live[j] && Touch(s.yard[q[k]], s.yard[j], 0)) { live[j] = 1; q.push_back(j); } } return false;
}
static bool TakesHeat(M t) { return t == M::Retort || t == M::SinterPress; }
static bool MakesSlag(M t) { return t == M::Smelter || t == M::GlassFurnace; }
static bool Precision(M t) { return t == M::Assembly || t == M::Separator; }
static bool Shielded(const State& s, const Machine& m) {
    for (const auto& f : s.yard)
        if (f.type == M::Fence && f.health >= .35 && Touch(m,f,5)) return true;
    return false;
}

// Directed edges: each receiver gets at most one benefit of each kind.
enum Edge { HeatFeed = 1, WaterFeed = 2, Slag = 4, Dust = 8 };
static int Links(const Machine& source, const Machine& sink) {
    const M a = source.type, b = sink.type;
    int flags = 0;
    if (TakesHeat(b) && (MakesSlag(a) || a == M::Reactor)) {
        flags = HeatFeed;
        if (b == M::SinterPress && MakesSlag(a)) flags |= Slag;
    } else if (a == M::Retort && (b == M::Electrolyser || b == M::PolymerReactor)) flags = WaterFeed;
    else if (Precision(b) && (a == M::SinterPress || a == M::AutoCutter)) flags = Dust;
    return flags && Touch(source,sink,0) ? flags : 0;
}

YardPreview PreviewPlace(const State& s, M type, int x, int y, int turn) {
    YardPreview v;
    v.joins = Joins(s,type,x,y,turn);
    if (!v.joins) return v;
    const Machine ghost{type,x,y,turn};
    const auto& d = Machines[int(type)];
    v.powerDelta = d.power;
    v.heatDelta = d.heat;
    if (type == M::Solar) v.powerDelta *= (1 + .25 * Stage(s,0)) * (s.dust > 0 && !Shielded(s,ghost) ? .5 : 1.);
    if (type == M::Radiator && s.dust > 0 && !Shielded(s,ghost)) v.heatDelta *= .6;
    int copy = 1;
    for (int i = 0; i < int(s.yard.size()); ++i) {
        const auto& m = s.yard[i];
        if (m.health < .35 || m.rate <= 0) continue;
        if (m.type == type) ++copy;
        int incoming = Links(m,ghost), outgoing = Links(ghost,m);
        if ((incoming & Dust) && Shielded(s,ghost)) incoming &= ~Dust;
        if ((outgoing & Dust) && Shielded(s,m)) outgoing &= ~Dust;
        const int links = incoming | outgoing;
        if (!links) continue;
        v.partners.push_back(i);
        v.heatLink |= bool(links & HeatFeed);
        v.waterLink |= bool(links & WaterFeed);
        v.slagLink |= bool(links & Slag);
        v.dustPenalty |= bool(links & Dust);
        const auto& other = Machines[int(m.type)];
        if ((incoming & HeatFeed) && !m.heatLink) v.heatDelta -= other.heat * std::pow(m.clock,1.32) * (1 - HeatDraw);
        if ((outgoing & WaterFeed) && !m.waterLink)
            v.powerDelta -= other.power * std::pow(m.clock,1.32) * (1 - WaterDraw);
    }
    if (v.heatLink && !TakesHeat(type)) v.heatDelta *= HeatDraw;
    if (v.waterLink && type != M::Retort) v.powerDelta *= WaterDraw;
    if (d.power <= -30) v.busScale = BusScale(copy);
    return v;
}

static void Trouble(State&, double); static void Work(State&, Outpost&, double); static void Late(State&, double);
// Between opening the Shade and deploying the first rig, a drone batch
// must not spend the parts needed at the far end of the flight.
double SharedReserve(const State& s, Item item) {
 if (!s.reserveShare || s.phase >= NPhases || PhaseReady(s)) return 0;
 const auto ore = Shared[s.phase].ore;
 return ore.item == item ? ore.n : 0;
}

// Only suggest a return when this load closes the gap. Account for a hot
// cutter on the flight home, docking and a few seconds of manoeuvring.
bool ReturnWithOre(const State& s, int job, double distanceMetres) {
 // A partially filled hold is enough when the entire remaining bill can run.
 if (s.queueOrder && !s.reserveShare && Load(s) > 0) {
  const auto need = OrderShortfall(s);
  const double share = std::clamp((StoreCap(s) - Stored(s)) / Load(s),0.,1.);
  bool any = false;
  for (int i = 0; i < NRaw; ++i) if (need[i] > 1e-6) {
   const double keep = Item(i) == Item::Ice || Item(i) == Item::Ammonia ? .94 : 1.;
   if (s.hold[i] * share * keep < need[i]) return false;
   any = true;
  }
  return any;
 }
 Stack goal{};
 if (job == 5 && !Has(s,U::Smelting)) {
  const auto& plans = Unlocks[int(U::Smelting)];
  if (s.cash < plans.credits) return false;
  goal = {plans.part, FirstIron};
 } else {
  constexpr int jobs[] = {8,14,17,20};
  static_assert(sizeof(jobs)/sizeof(*jobs) == NPhases);
  if (s.phase >= NPhases || job != jobs[s.phase]) return false;
  const auto& order = Shared[s.phase];
  if (!SharedReserve(s,order.ore.item) || s.store[int(order.part.item)] < PartnerParts(s)) return false;
  goal = order.ore;
 }
 const int i = int(goal.item);
 const double need = goal.n - s.store[i];
 const double load = Load(s);
 if (need <= 0 || load <= 0 || s.hold[i] < need) return false;
 // Dock transfers all minerals in proportion when the store is nearly full.
 const double room = StoreCap(s) - Stored(s);
 double incoming = s.hold[i] * std::clamp(room / load,0.,1.);
 if (goal.item == Item::Ice) {
  const double seconds = (9 + .47 * std::sqrt(std::max(0.,distanceMetres))) * Hull(s).leg + 30;
  incoming *= std::exp(-.025 * seconds * HoursPerSecond * (1 + s.toolHeat));
 }
 return incoming >= need;
}

static double ReservedStock(const State& s, Item item) {
 if (const double held = SharedReserve(s,item); held > 0) return held;
 // Slag glass can otherwise consume each delivery before the press unlocks.
 if (item == Item::Rock && Has(s,U::Fabrication) && !Has(s,U::Sintering))
  return Unlocks[int(U::Sintering)].parts;
 if (s.phase != 2 || !s.outposts.empty() || !Has(s, U::Outposts)) return 0;
 return item == Item::Frame ? 3 : item == Item::Motor ? 1 : 0;
}
// Decimal recipes can leave 1.1999999999999997 t for a 1.2 t batch.
bool HasInputs(const State& s, const RecipeDef& r) {
 for (auto input : r.in)
  if (input.n > 0 && s.store[int(input.item)] - ReservedStock(s,input.item) + 1e-8 < input.n) return false;
 return true;
}
static bool StartBatch(State& s, const RecipeDef& r) {
 if (!HasInputs(s, r)) return false;
 for (auto input : r.in) if (input.n > 0) {
  auto& stock = s.store[int(input.item)];
  stock = std::max(0., stock - input.n);
 }
 return true;
}
// Work back from finished goods to ore, rounding up whole batches. Credit
// each unit in stock or in a running machine once, even across shared inputs.
const WorkshopPlan& Workshop(int job) {
 static const WorkshopPlan empty;
 switch (job) {
 case 8: { static const WorkshopPlan p{{U::Fabrication,U::GlassWorks}, {M::Fabricator,M::GlassFurnace}}; return p; }
 case 12: { static const WorkshopPlan p{{U::Storage,U::Electrolysis,U::Polymers}, {M::Silo,M::PolymerReactor}}; return p; }
 case 13: { static const WorkshopPlan p{{U::Netting,U::Decoys}, {M::Decoy}}; return p; }
 case 14: { static const WorkshopPlan p{{U::Sintering,U::Assembling}, {M::SinterPress,M::Assembly}}; return p; }
 case 16: { static const WorkshopPlan p{{U::Outposts}, {}}; return p; }
 case 20: { static const WorkshopPlan p{{U::Separation}, {M::Separator}}; return p; }
 default: return empty;
 }
}
std::array<double,NItems> OrderShortfall(const State& s) {
 std::array<double,NItems> missing{};
 if (s.phase >= NPhases) return missing;
 auto free = s.store;
 if (s.reserveShare) {
  const auto item = Shared[s.phase].ore.item;
  free[int(item)] = std::max(0.,free[int(item)] - SharedReserve(s,item));
 }
 if (s.queueJob != 16) for (auto part : {Item::Frame, Item::Motor}) free[int(part)] = std::max(0., free[int(part)] - ReservedStock(s,part));
 for (const auto& m : s.yard) if (m.recipe >= 0 && m.has) {
  const auto& r = Recipes[m.recipe];
  free[int(r.out)] += r.n;
 }
 auto require = [&](auto&& self, Item item, double n) -> void {
  const int i = int(item);
  free[i] -= n;
  if (free[i] >= -1e-8) return;
  for (int k = 0; k < FirstAlt; ++k) {
   const auto& r = Recipes[k];
   if (r.out != item) continue;
   const double batches = std::ceil((-free[i] - 1e-8) / r.n);
   free[i] += batches * r.n;
   missing[i] += batches * r.n;
   for (auto q : r.in) if (q.n > 0) self(self, q.item, batches * q.n);
   return;
  }
  missing[i] = -free[i];
 };
 if (s.queueJob) {
  const auto& plan = Workshop(s.queueJob);
  for (U u : plan.plans) if (!Has(s,u)) {
   const auto& d = Unlocks[int(u)];
   require(require,d.part,d.parts);
  }
  for (M type : plan.machines) {
   if (std::any_of(s.yard.begin(),s.yard.end(),[&](const Machine& m){return m.type == type;})) continue;
   const auto& d = Machines[int(type)];
   require(require,Item::Frame,d.frames);
   require(require,Item::Circuit,d.circuits);
   require(require,Item::Motor,d.motors);
  }
  if (s.queueJob == 16 && s.outposts.empty()) {
   require(require,Item::Frame,3);
   require(require,Item::Motor,1);
  }
  if (s.queueJob == 12 && !s.sails) {
   const auto sail = SailNeed(0);
   for (int k = 0; k < 4; ++k) require(require,sail[k].item,sail[k].n - s.sailGiven[k]);
  }
 }
 // The charter queue must keep repair steel available after a raid.
 if (std::any_of(s.yard.begin(), s.yard.end(), [](const Machine& m) { return m.health < .35; }))
  require(require, Item::Steel, 1.5);
 if (s.queueJob == 12 || s.queueJob == 13 || s.queueJob == 16) return missing;
 for (int k = 0; k < 4; ++k) {
  auto q = Phases[s.phase].need[k];
  if (q.n > s.given[k]) require(require, q.item, q.n - s.given[k]);
 }
 return missing;
}
void Tick(State& s, double dt) {
	if (dt <= 0) return; s.hours += dt;
    // Transit advances the yard clock by the full leg, even when fast-forwarded.
    if (!s.book.home) {
        const double exposure = dt * (1 + s.toolHeat) * (1 - Has_(s, Perk::Insulation));
        for (Item ice : {Item::Ice, Item::Ammonia}) {
            double& mass = s.hold[int(ice)];
            if (mass <= 0) continue;
            const double before = mass;
            mass *= std::exp(-exposure * (ice == Item::Ice ? .025 : .09));
            if (mass < .0001) mass = 0;
            if (ice == Item::Ice && !mass && s.sampleMark == 14 && !s.sampleDelivered) s.sampleMark = 0;
            s.out.vented += before - mass;
        }
    }
    int n = int(s.yard.size());
    // Transit may tick many times per frame. Reuse scratch storage per worker.
    thread_local std::vector<char> live, on;
    thread_local std::vector<int> q;
    thread_local std::vector<double> cool;
    live.assign(n,0); q.clear();
	for (int i = 0; i < n; i++) if (s.yard[i].type == M::Hopper) { live[i] = 1; q.push_back(i); }
	auto carries = [&](int i) { M t = s.yard[i].type; return t == M::Conveyor || t == M::Hopper || t == M::Silo; };
	for (size_t k = 0; k < q.size(); k++) if (carries(q[k])) for (int j = 0; j < n; j++) if (!live[j] && Touch(s.yard[q[k]], s.yard[j], 0)) { live[j] = 1; q.push_back(j); }
	const bool queue = s.queueOrder && s.phase < NPhases;
 auto pending = queue ? OrderShortfall(s) : std::array<double,NItems>{};
 double make = 0, use = 0; on.assign(n,0); cool.assign(n,0);
	for (int i = 0; i < n; i++) {
		auto& m = s.yard[i]; const auto& d = Machines[int(m.type)]; m.rate = 0; m.heatLink = m.waterLink = m.slagLink = m.dustPenalty = false; m.busScale = 1; m.why = ""; if (m.health < .35) { m.why = "Damaged"; continue; } if (s.shut && m.type != M::Radiator && m.type != M::Conveyor && d.power < 0) { m.why = "Shut down"; continue; }
		if (d.power > 0) { make += d.power * (m.type == M::Solar && s.dust > 0 && !Near(s, i, M::Fence, 5) ? .5 : 1) * (m.type == M::Solar ? 1 + .25 * Stage(s, 0) : 1); on[i] = 1; m.rate = 1; continue; }
		if (m.type == M::Conveyor || m.type == M::Radiator || m.type == M::Net || m.type == M::Wall || m.type == M::Decoy) continue; if (m.type == M::Fence || m.type == M::Vault || m.type == M::Watch) { on[i] = 1; use -= d.power; continue; } if (!live[i]) { m.why = "Not joined to a hopper"; continue; }
		if (m.type == M::AutoCutter && StoreCap(s) - Stored(s) < 1) { m.why = "Storage full"; continue; }
		if (queue && m.recipe >= 0 && !m.has) {
   int next = -1;
   for (int k = FirstAlt - 1; k >= 0; --k) {
    const auto& r = Recipes[k];
    if (r.at != m.type || pending[int(r.out)] <= 1e-8) continue;
    if (HasInputs(s,r)) { next = k; break; }
   }
   if (next < 0) { m.why = "Waiting for charter work"; continue; }
   m.recipe = next;
  }
  if (!queue && m.recipe >= 0 && Has(s, U::Foreman) && !m.has) {  // move to whatever is furthest below its stock level
			double worst = 1; for (int r = 0; r < int(Recipes.size()); r++) { int o = int(Recipes[r].out); if (Recipes[r].at != m.type || !RecipeAllowed(s, r) || s.keep[o] <= 0) continue; bool ok = HasInputs(s, Recipes[r]); double f = s.store[o] / s.keep[o]; if (ok && f < worst) { worst = f; m.recipe = r; } }
		}
		if (m.recipe >= 0 && !m.has) {
			const auto& r = Recipes[m.recipe]; if (int(r.out) < int(Item::Frame) && StoreCap(s) - Stored(s) < r.n && r.n > r.in[0].n) { m.why = "Storage full"; continue; }
			if (!StartBatch(s, r)) {
    m.why = "Waiting for input";
    for (auto input : r.in) if (input.n > 0 && ReservedStock(s,input.item) > 0 && s.store[int(input.item)] >= input.n && s.store[int(input.item)] < input.n + ReservedStock(s,input.item))
     m.why = SharedReserve(s,input.item) ? "Ore reserved for shared build" : input.item == Item::Rock ? "Rock reserved for Sintering" : "Parts reserved for first rig";
    continue;
   }
   m.has = true; if (queue) pending[int(r.out)] -= r.n;
		}
		on[i] = 1; use -= d.power * std::pow(m.clock, 1.32);
	}
    // Establish active edges before allocating power. The order of s.yard
    // is placement order. Idle and broken machines leave their bus slot free.
    std::array<int,NMachines> copies{};
    if (make > 0 || Has(s,U::NightShift)) for (int i = 0; i < n; ++i) {
        if (!on[i]) continue;
        auto& m = s.yard[i];
        const auto& d = Machines[int(m.type)];
        if (d.power <= -30) m.busScale = BusScale(++copies[int(m.type)]);
        if (!m.has) continue;
        for (int j = 0; j < n; ++j) {
            if (!on[j]) continue;
            auto& source = s.yard[j];
            const int links = Links(source,m);
            if (links & HeatFeed) source.heatLink = m.heatLink = true;
            if (links & Slag) m.slagLink = true;
            if (links & WaterFeed) m.waterLink = true;
            if (links & Dust) m.dustPenalty = true;
        }
        if (m.dustPenalty && Shielded(s,m)) m.dustPenalty = false;
        if (m.waterLink) use += d.power * std::pow(m.clock,1.32) * (1 - WaterDraw);
    }
    double p = use > 0 ? std::min(1., make / use) : 1; if (Has(s, U::NightShift)) p = std::max(p, .5); s.power = make; s.use = use;
    auto heatLoad = [&](int i) {
        const auto& m = s.yard[i];
        return Machines[int(m.type)].heat * (m.heatLink && !TakesHeat(m.type) ? HeatDraw : 1.);
    };
	for (int i = 0; i < n; i++) if (s.yard[i].type == M::Radiator) {  // each radiator shares its capacity between the hot machines it reaches
		double want = 0; for (int j = 0; j < n; j++) if (on[j] && Machines[int(s.yard[j].type)].heat > 0 && Touch(s.yard[i], s.yard[j], 2)) want += heatLoad(j);
		if (want > 0) for (int j = 0; j < n; j++) if (on[j] && Machines[int(s.yard[j].type)].heat > 0 && Touch(s.yard[i], s.yard[j], 2)) cool[j] += 45 * (s.dust > 0 && !Near(s, i, M::Fence, 5) ? .6 : 1) * heatLoad(j) / want;
	}
	for (int i = 0; i < n; i++) if (on[i]) {
		auto& m = s.yard[i]; const auto& d = Machines[int(m.type)]; double h = d.heat > 0 ? std::clamp(cool[i] / (heatLoad(i) * std::pow(m.clock, 1.32)), .2, 1.) : 1; m.rate = h * (d.power < 0 ? p : 1) * m.clock * (m.heatLink && TakesHeat(m.type) ? HeatSpeed : 1.) * m.busScale * (m.dustPenalty ? DustSpeed : 1.); if (h < .99) m.why = "Running hot: add radiators"; else if (d.power < 0 && p < .99) m.why = "Short of power";
		if (m.type == M::AutoCutter) { static const double mix[5] = {.3, .16, .2, .14, .2}; for (int k = 0; k < 5; k++) s.store[k] += mix[k] * .16 * dt * m.rate; s.wake += .05 * dt; }
		if (m.recipe < 0) continue; const auto& r = Recipes[m.recipe]; m.done += dt * m.rate * Pace(s, m.type) / r.hours; s.wake += .02 * dt * m.rate;
		while (m.done >= 1 && m.has) { m.done -= 1; s.store[int(r.out)] += r.n; s.made[int(r.out)] += r.n;
            backers::Meter(s,r.n * Items[int(r.out)].price);
            // Refund only completed blocks. Cancelled batches already return all inputs.
            if (m.slagLink) for (auto input : r.in)
                if (input.item == Item::Rock) s.store[int(Item::Rock)] += input.n * SlagReturn;
            m.has = !queue && StartBatch(s, r); if (!m.has) m.done = 0; }
	}
	bool driver = false; for (int i = 0; i < n; i++) driver |= s.yard[i].type == M::MassDriver && s.yard[i].rate > .5;
	for (int i = 0; i < NItems; i++) s.demand[i] = std::min(1., s.demand[i] + .003 * dt * (driver ? 2 : 1) * Water(s).market);
	if (!queue && Has(s, U::StandingOrders)) for (int i = int(Item::Water); i < NItems; ++i) {
  const double extra = s.store[i] - std::max(s.keep[i], ReservedStock(s,Item(i)));
  if (s.keep[i] > 0 && i != int(Item::Drone) && extra > 0 && s.demand[i] > .6)
   Sell(s, Item(i), std::min(extra, Items[i].depth * .02 * dt));
 }
	Late(s, dt); Trouble(s, dt); for (auto& o : s.outposts) Work(s, o, dt);
	if (s.split || s.backer == 2) for (auto& m : s.yard) m.health = std::min(1., m.health + ((s.split ? .004 : 0) + (s.backer == 2 ? .002 : 0)) * dt);
	if (s.drones[2] > 0) for (auto& m : s.yard) m.health = std::min(1., m.health + .01 * dt * s.drones[2]);
	if (s.drones[2] > 0) s.hull = std::min(1., s.hull + .01 * dt * s.drones[2]);
	for (size_t i = 0; i < s.board.size();) if (s.board[i].due < s.hours) s.board.erase(s.board.begin() + long(i)); else i++;
	if (int(s.board.size()) < Water(s).board) Post(s);
}
// ---------------------------------------------------------------- money
static double Parcel(const State& s, Item i) { return Fitted(s, 4, 2) && Items[int(i)].tier >= Tier::Rare ? 13. / 12 : 1; }
double Price(const State& s, Item i) { return Items[int(i)].price * s.demand[int(i)] * Parcel(s, i) * backers::Spot(s,i); }
static double LienCut(const State& s, double gross) {
 return std::min(s.lien, std::max(0.,gross-s.lienPauseLeft) * LienShare);
}
double TakeHome(const State& s, double gross) {
 const double afterDebt = gross - LienCut(s,gross);
 return afterDebt - (s.split ? afterDebt * CrewShare : 0);
}
void Earn(State& s, double v) {
 const double cut = LienCut(s,v);
 s.cash += TakeHome(s, v);
 s.shared += s.split ? (v - cut) * CrewShare : 0;
 s.lien -= cut;
 s.lienPauseLeft = std::max(0.,s.lienPauseLeft-v);
}
// Recommend only charted, unworked metal in the home field. Never reveal a survey.
int MetalRun(const State& s) {
 int best = -1;
 double distance = 0;
 for (int i = 0; i < int(s.sites.size()); ++i) {
  const auto& t = s.sites[i];
  if (t.zone || !t.saved || t.rock != Rock::Metal || t.outpost || t.tonnes < 1) continue;
  const double d = t.x*t.x + t.y*t.y + t.z*t.z;
  if (best < 0 || d < distance) { best = i; distance = d; }
 }
 return best;
}
struct Sale { double gross, demand; };
static Sale OfferFor(const State& s, Item i, double n) {
 n = std::min(n, s.store[int(i)]);
 if (n <= 0) return {0, s.demand[int(i)]};
 const double d0 = s.demand[int(i)], floorPrice = .2;
 const double depth = Items[int(i)].depth * (1 + .25 * Stage(s, 1)) *
     (Fitted(s, 4, 1) && Items[int(i)].tier == Tier::Common ? 1.2 : 1);
 const double k = std::log(2.) / depth;
 // Integrate only until demand bottoms out. Sell the rest at the floor,
 // so dividing the same cargo into parcels cannot change the proceeds.
 const double falling = std::min(n, std::log(std::max(d0, floorPrice) / floorPrice) / k);
 const double d1 = std::max(floorPrice, d0 * std::exp(-k * n));
 const double units = -d0 * std::expm1(-k * falling) / k + floorPrice * (n - falling);
 return {Items[int(i)].price * Parcel(s, i) * backers::Spot(s,i) * units, d1};
}
double SaleNet(const State& s, Item i, double n) {
 return TakeHome(s, OfferFor(s, i, n).gross);
}
double Sell(State& s, Item i, double n) {
 n = std::min(n, s.store[int(i)]);
 if (n <= 0) return 0;
 const auto sale = OfferFor(s, i, n);
 s.supplied += n * Items[int(i)].price;
 s.store[int(i)] -= n;
 s.demand[int(i)] = sale.demand;
 Earn(s, sale.gross);
 return sale.gross;
}
// Manual sales remain unrestricted. Quote and execute the same basket.
static double CommonLot(const State& s, Item i, bool reserveIron) {
 const double keep = reserveIron && i == Item::IronOre ? FirstIron : SharedReserve(s,i);
 return std::max(0., s.store[int(i)] - keep);
}
double CommonNet(const State& s, bool reserveIron) {
 double gross = 0;
 for (int i = 1; i <= int(Item::Silicate); ++i)
  gross += OfferFor(s, Item(i), CommonLot(s, Item(i), reserveIron)).gross;
 return TakeHome(s, gross);
}
double SellCommon(State& s, bool reserveIron) {
 const double before = s.cash;
 for (int i = 1; i <= int(Item::Silicate); ++i)
  Sell(s, Item(i), CommonLot(s, Item(i), reserveIron));
 return s.cash - before;
}
const char* CanBuy(const State& s, Item i, double n) { if (!Items[int(i)].buyable) return "Not for sale"; if (i < Item::Frame && Stored(s) + n > StoreCap(s) + 1e-6) return "No room in store"; return s.cash < Items[int(i)].price * BuyMarkup * n ? "Not enough money" : nullptr; }
bool Buy(State& s, Item i, double n) { double c = Items[int(i)].price * BuyMarkup * n; if (CanBuy(s, i, n)) return false; s.cash -= c; s.store[int(i)] += n; return true; }
static void Fleet(State& s) { s.hulls[0] = true; for (int i = 1; i < NShips; i++) s.hulls[i] = s.hulls[i] || Has(s, HullUnlock[i]); }  // owned hulls follow the unlocks
const char* CanUnlock(const State& s, U x) {
	const auto& d = Unlocks[int(x)]; if (s.has[int(x)]) return "Owned"; if (d.need1 >= 0 && !s.has[d.need1]) return Unlocks[d.need1].name; if (d.need2 >= 0 && !s.has[d.need2]) return Unlocks[d.need2].name;
	if (d.rank > Rank(s, d.rock)) return "Learn more about this rock"; if (s.cash < backers::Credits(s,x)) return "Not enough credits"; if (s.store[int(d.part)] < d.parts) return "Missing parts"; return nullptr;
}
bool Unlock(State& s, U x) { if (CanUnlock(s, x)) return false; const auto& d = Unlocks[int(x)]; s.cash -= backers::Credits(s,x); s.store[int(d.part)] -= d.parts; s.has[int(x)] = true; Fresh(s); Fleet(s); if (x == U::SecondYard) SetLine(s, 3); WriteUp(s); return true; }
void Post(State& s) {
	int guard = 0; bool makes = s.phase < 1; for (const auto& m : s.yard) makes |= m.recipe >= 0 && Recipes[m.recipe].out != Item::Water;  // nobody orders parts from a yard with no machines
	while (int(s.board.size()) < Water(s).board && guard++ < 60) {
		int i = 1 + int(Rand(s) * (NItems - 1)); if (int(Items[i].tier) > std::min(s.phase, 2) || i == int(Item::Drone) || i == int(Item::CutHead) || i == int(Item::Core) || (i >= int(Item::Magnet) && !Has(s, U::Assembling)) || (i == int(Item::Motor) && !Has(s, U::Assembling)) || ((i == int(Item::Frame) || i >= int(Item::Circuit)) && !Has(s, U::Fabrication)) || ((i == int(Item::Copper) || i == int(Item::Alloy)) && !Has(s, U::Smelting)) || (i >= int(Item::Relief) && !Has(s, U::SupplyRelief)) || ((i == int(Item::Kick) || i == int(Item::Patch) || i == int(Item::Foam)) && !Has(s, U::SupplyField))) continue;
		if (i == int(Item::Pgm) && !Has(s, U::Separation)) continue; if (i == int(Item::Polymer) && !Has(s, U::Polymers)) continue; if (i == int(Item::Glass) && !Has(s, U::GlassWorks)) continue; if (i == int(Item::Propellant) && !Has(s, U::Electrolysis)) continue; if (i == int(Item::Block) && !Has(s, U::Sintering)) continue;
		if (!makes && i > int(Item::Water)) continue; if (i == int(Item::Steel) && !Has(s, U::Smelting)) continue; bool dup = false; for (auto& c : s.board) dup |= int(c.item) == i; if (dup) continue;
		double n = std::max(1., std::round(Items[i].depth * (.08 + .10 * Rand(s)))); s.board.push_back({Item(i), n, std::round(n * Items[i].price * (1.35 + .3 * Rand(s)) * Water(s).contract * (s.inquiry[3] == 1 ? 1.1 : 1.) * (1 + Has_(s, Perk::Orders)) / 50) * 50 * (s.backer == 1 ? 1.15 : 1.), s.hours + 90 + 90 * Rand(s), -1});
	}
}
bool Fill(State& s, int i) { if (i < 0 || i >= int(s.board.size())) return false; auto c = s.board[i]; if (s.store[int(c.item)] < c.n) return false; s.store[int(c.item)] -= c.n; s.supplied += c.n * Items[int(c.item)].price; Earn(s, backers::Pay(s,c)); s.filled++; s.board.erase(s.board.begin() + i); Post(s); if (s.filled % 2 == 0) Rumour(s); WriteUp(s); return true; }
bool Assign(State& s, int j, int d) {
	int cap = 0, used = s.drones[0] + s.drones[1] + s.drones[2]; for (auto& m : s.yard) cap += m.type == M::Hangar ? 4 : 0; U need[] = {U::CatchDrones, U::HaulDrones, U::RepairDrones}; if (j < 0 || j > 2 || !Has(s, need[j])) return false;
	if (d > 0) { if (used >= cap || s.store[int(Item::Drone)] < 1) return false; s.store[int(Item::Drone)] -= 1; s.drones[j]++; return true; } if (s.drones[j] < 1) return false; s.drones[j]--; s.store[int(Item::Drone)] += 1; return true;
}
// ---------------------------------------------------------------- the field
double Dist(const Site& t) { return std::sqrt(t.x * t.x + t.y * t.y + t.z * t.z); }
static Item Vein(State& s, Rock r, int zone) {
	const auto& z = Zones[zone]; const double ear = 1 + .06 * Stage(s, 4); if (Rand(s) > z.vein * ear) return Item::Rock; double w[8], sum = 0; for (int i = 0; i < 8; i++) { w[i] = Rocks[int(r)].veins[i] * z.tier[int(Items[5 + i].tier)] * (Items[5 + i].tier >= Tier::Rare ? 1 + .16 * Stage(s, 4) : 1); sum += w[i]; }
	double k = Rand(s) * sum; for (int i = 0; i < 8; i++) { if (w[i] > 0 && k < w[i]) return Item(5 + i); k -= w[i]; } return Item::Rock;
}
Spot Place(State& s, int zone) {  // the Shoals ring the yard; every region past them lies one way out, so it is a place and not a distance
	const auto& z = Zones[zone]; const double u = std::sqrt(Rand(s)), a = Rand(s) * 6.2831853, h = Rand(s) - .5;
	if (zone == 2) return {ShadeAt.x + std::cos(a) * u * 1700, ShadeAt.y + std::sin(a) * u * 1700, ShadeAt.z + h * 700};
	const double way = zone == 1 ? -2.25 + (a / 6.2831853 - .5) * 1.0 : zone == 3 ? .75 + (a / 6.2831853 - .5) * .6 : a, d = z.near + (z.far - z.near) * u; return {std::cos(way) * d, std::sin(way) * d, h * d * (zone ? .14 : .28)};
}
static Site NewSite(State& s, int zone) {
	static const double odds[NZones][NRocks] = {{.40, .24, .20, .16, 0, 0}, {.16, .20, .18, .20, .18, .08}, {.10, .20, .16, .22, .16, .16}, {.06, .18, .14, .22, .20, .20}};
	double k = Rand(s); int r = 0; while (r < NRocks - 1 && k > odds[zone][r]) k -= odds[zone][r++]; Site t{Rock(r), zone, Grade::Normal, 0, 0, 0, 0, 0}; k = Rand(s); t.grade = k < .3 ? Grade::Poor : k < .82 ? Grade::Normal : Grade::Rich;
	const Spot at = Place(s, zone); t.x = at.x; t.y = at.y; t.z = at.z; t.radius = 7 + 16 * Rand(s) * Rand(s); t.tonnes = 24 + t.radius * 5; t.vein = Vein(s, t.rock, zone);
	if (t.vein != Item::Rock) { static const double size[] = {0, 9, 4, .3, .07}; t.left = size[int(Items[int(t.vein)].tier)] * (.6 + .8 * Rand(s)) * (t.grade == Grade::Rich ? 1.5 : 1); } t.heard = (Stage(s, 4) + 1) / 2; return t;
}
bool backers::Answer(State& s, int i, int choice) {
 if (!Available(s,i) || choice < 1 || choice > (i == 3 ? 3 : 2)) return false;
 s.bargains[i] = choice;
 if (choice == 2) return true;
 auto shift = [&](int f, int n) { s.standing[f] = std::clamp(s.standing[f]+n,-3,3); };
 if (i == 3) {
  s.freeRepairs = 3;
  shift(choice == 1 ? 0 : 1,1);
  return true;
 }
 shift(i,1);
 shift((i+2)%3,-1);
 if (!i) s.lienPauseLeft = 40000;
 else if (i == 1) {
  s.store[int(Item::Frame)] += 3;
  ++s.store[int(Item::Motor)];
 } else {
  auto t = NewSite(s,1);
  t.rock = Rock::Metal;
  t.grade = Grade::Rich;
  t.vein = Item::PgmOre;
  t.left = 6;
  t.heard = 3;
  t.saved = true;
  s.sites.push_back(t);
 }
 return true;
}
// Gunnel's marked rocks: one in each region past the Shoals. Saves from before they existed get them when they load.
static void Marks(State& s) {
	static const Site M_[] = {{Rock::Hollow, 1, Grade::Poor, -4700, -3900, 420, 17, 160, Item::Rock, 0, 0, false, false, 6}, {Rock::Hollow, 2, Grade::Rich, ShadeAt.x + 620, ShadeAt.y - 480, ShadeAt.z + 90, 18, 180, Item::PgmOre, 9, 0, false, false, 11}, {Rock::Icy, 3, Grade::Rich, 19800, 18600, 1900, 46, 34000, Item::Rock, 0, 0, false, false, 14}};
	for (auto& m : M_) if (s.fieldsMade > m.zone && Marked(s, m.mark) < 0) { for (int i = 0; i < int(s.sites.size()); i++) { auto& o = s.sites[i]; double x = o.x - m.x, y = o.y - m.y, z = o.z - m.z; if (!o.mark && !o.outpost && x * x + y * y + z * z < 9e4) { o.x += 700; o.y -= 500; } } s.sites.push_back(m); }
}
void MakeField(State& s, int zone) {
	for (int i = 0; i < 14; i++) s.sites.push_back(NewSite(s, zone)); if (zone == 0) { auto& f = s.sites[0]; f = Site{Rock::Rubble, 0, Grade::Normal, 520, -260, 60, 12, 90, Item::Sulfide, 4}; s.sites[1] = Site{Rock::Metal, 0, Grade::Normal, -640, 610, 90, 11, 79}; s.sites[1].saved = true;
  // The charter lists one nearby source of ice and one of silicate.
  for (int i : {2, 3}) {
   auto& t = s.sites[i];
   t.rock = i == 2 ? Rock::Icy : Rock::Monolith;
   t.saved = true;
   t.vein = Item::Rock;
   t.left = 0;
  }
  }  // a fair first rock with something to find, and the iron for the smelter, on the chart from the start
	for (int i = 0; i < 3; i++) { const Spot at = Place(s, zone); int p = FirstAlt + int(Rand(s) * (NRecipes - FirstAlt)), q; do q = FirstAlt + int(Rand(s) * (NRecipes - FirstAlt)); while (q == p); s.wrecks.push_back({zone, at.x, at.y, at.z, p, q}); }
	// The construction survey identifies industrial seams, not their grade.
 // Keep the host rock and vein compatible. No soundings or cargo are credited.
 const auto seam = [&](int slot, Rock host, Item mineral, double tonnes) {
  auto& site = s.sites[s.sites.size() - 1 - slot];
  site.saved = true;
  site.rock = host;
  site.vein = mineral;
  site.left = tonnes;
 };
 if (zone == 1) {
  seam(0, Rock::Metal, Item::Sulfide, 14);
  seam(1, Rock::Icy, Item::Ammonia, 6);
 } else if (zone == 2) {
  seam(0, Rock::Metal, Item::Chromite, 14);
  seam(1, Rock::Monolith, Item::RareEarth, 6);
  seam(2, Rock::Rubble, Item::Sulfide, 14);
 } else if (zone == 3) {
  seam(0, Rock::Metal, Item::PgmOre, 8);
  seam(1, Rock::Monolith, Item::Lonsdaleite, .4);
  seam(2, Rock::Metal, Item::Chromite, 16);
  seam(3, Rock::Rubble, Item::Sulfide, 10);
  // A burst destroys diamond. Leave a second independent face to cut.
  seam(4, Rock::Metal, Item::Lonsdaleite, .35);
 }
 s.fieldsMade = zone + 1; Marks(s);
}
static void Charted(State&);
void Refresh(State& s) {
	Charted(s);
	for (auto& t : s.sites) if ((t.tonnes < 4 || (t.sold >= 0 && s.hours > t.sold + SurveyTurn)) && !t.outpost && !t.mark && t.named < 0) t = NewSite(s, t.zone);
	auto stock = [&](Rock r) { for (int z = 0; z < std::min(s.fieldsMade, NZones); z++) { bool any = false; Site* spare = nullptr; for (auto& t : s.sites) { if (t.zone != z || t.outpost || t.mark || t.named >= 0) continue; any |= t.rock == r && t.tonnes > 12 && t.sold < 0; if (!t.heard && !t.saved && t.rock != r && t.tonnes > 4) spare = &t; } if (!any && spare) for (int k = 0; k < 60 && spare->rock != r; k++) *spare = NewSite(s, z); } };
	if (Owns(s, 2)) stock(Rock::Monolith);
	if (Owns(s, 4)) stock(Rock::Icy);  // a hull built for one kind of rock is never left without any
}
bool Give(State& s, int k, double n) {
	if (s.phase >= NPhases || k < 0 || k > 3) return false; auto q = Phases[s.phase].need[k]; n = std::min({n, q.n - s.given[k], s.store[int(q.item)]}); if (n <= 0) return false; s.supplied += n * Items[int(q.item)].price; s.store[int(q.item)] -= n; s.given[k] += n; return true;
}
bool PhaseReady(const State& s) { if (s.phase >= NPhases) return false; for (int k = 0; k < 4; k++) if (s.given[k] + 1e-6 < Phases[s.phase].need[k].n) return false; return true; }
static bool FinishPhase(State& s, double fee) { s.queueJob = 0; s.queueOrder = s.reserveShare = false; Earn(s, fee); s.news.push_back({std::string(Phases[s.phase].name) + " finished. " + Phases[s.phase].what, s.hours}); s.phase++; Fresh(s); s.given.fill(0); if (s.phase < NZones) MakeField(s, s.phase); return true; }
bool Advance(State& s) { return PhaseReady(s) && FinishPhase(s, Phases[s.phase].reward); }
// Credit parts already delivered. The partner keeps other deliveries on site.
double PartnerParts(const State& s) {
 if (s.phase >= NPhases) return 0;
 auto part = Shared[s.phase].part;
 for (int i = 0; i < 4; ++i)
  if (Phases[s.phase].need[i].item == part.item) part.n -= s.given[i];
 return std::max(0., part.n);
}
bool CanPartner(const State& s) {
 if (s.phase >= NPhases || PhaseReady(s)) return false;
 const auto& d = Shared[s.phase];
 return s.store[int(d.ore.item)] >= d.ore.n && s.store[int(d.part.item)] >= PartnerParts(s);
}
bool Partner(State& s) {
 if (!CanPartner(s)) return false;
 const auto& d = Shared[s.phase];
 for (auto q : {d.ore, Stack{d.part.item, PartnerParts(s)}}) {
  s.store[int(q.item)] -= q.n;
  s.supplied += q.n * Items[int(q.item)].price;
 }
 return FinishPhase(s, d.fee);
}
bool GiveSail(State& s, int k, double n) { if (s.phase < 1 || s.sails >= NSails || k < 0 || k > 3) return false; auto q = SailNeed(s.sails)[k]; n = std::min({n, q.n - s.sailGiven[k], s.store[int(q.item)]}); if (n <= 1e-9) return false; s.supplied += n * Items[int(q.item)].price; s.store[int(q.item)] -= n; s.sailGiven[k] += n; return true; }
bool SailReady(const State& s) { if (s.phase < 1 || s.sails >= NSails) return false; for (int k = 0; k < 4; k++) if (s.sailGiven[k] + 1e-6 < SailNeed(s.sails)[k].n) return false; return true; }
double SailReward(int k) { double t = 0; for (auto q : SailNeed(k)) t += q.n * Items[int(q.item)].price; return t * SailPay; }
double SailReward(const State& s) { return s.sails < NSails ? SailReward(s.sails) * Water(s).sail / SailPay * (s.inquiry[3] == 2 ? 1.1 : 1.) : 0; }
bool LaunchSail(State& s) { if (!SailReady(s)) return false; Earn(s, SailReward(s)); s.sails++; s.sailGiven.fill(0); for (auto& d : Dispatches) if (d.sails == s.sails) s.news.push_back({d.text, s.hours}); WriteUp(s); return true; }
Impact Impact_(const State& s) {
	Impact m; double done[NPhases]; for (int p = 0; p < NPhases; p++) { double a = 0, n = 0; for (int k = 0; k < 4; k++) if (Phases[p].need[k].n > 0) { a += p < s.phase ? 1 : p > s.phase ? 0 : std::min(1., s.given[k] / Phases[p].need[k].n); n++; } done[p] = a / n; }
	m.beacons = done[0]; m.dock = done[1]; m.relay = done[2]; m.mirror = done[3]; m.city = std::min(1., std::log1p(s.supplied / 3000) / std::log1p(2.0e7 / 3000)); m.traffic = s.supplied > 0 ? 1 + int(m.city * 17) : 0;
	if (s.sails < NSails && s.phase > 0) { double a = 0, n = 0; for (int k = 0; k < 4; k++) { auto q = SailNeed(s.sails)[k]; if (q.n > 0) { a += std::min(1., s.sailGiven[k] / q.n); n++; } } m.sail = a / n; }
	m.section = (s.sails + m.sail) / NSails; m.awning = .31 + .33 * m.section; m.warming = .9 - .7 * m.section; return m;
}
bool Salvage(State& s, int w, bool first) { if (w < 0 || w >= int(s.wrecks.size()) || s.wrecks[w].done) return false; auto& k = s.wrecks[w]; k.done = true; int r = first ? k.a : k.b; if (s.drawings[r]) r = first ? k.b : k.a; if (s.drawings[r]) { Earn(s, 8000); return true; } /* only scrap in this one, which is nothing new */ s.drawings[r] = true; Fresh(s); s.news.push_back({std::string("Drawing recovered: ") + Recipes[r].alt, s.hours}); return true; }
// Prefer a surveyed deposit, then ore remaining. Skip claims the first rig cannot work.
int RigRun(const State& s) {
 int best = -1;
 for (int i = 0; i < int(s.sites.size()); ++i) {
  const auto& t = s.sites[i];
  if (t.zone > s.phase || t.outpost || t.mark || t.named >= 0 || t.sold >= 0 || t.tonnes < 4) continue;
  if (Rocks[int(t.rock)].spin > 0 && !Has(s, U::SpinMatch)) continue;
  if (best < 0 || (t.heard >= 4) > (s.sites[best].heard >= 4) ||
      ((t.heard >= 4) == (s.sites[best].heard >= 4) && t.tonnes > s.sites[best].tonnes)) best = i;
 }
 return best;
}
const char* CanSettle(const State& s, int i) {
	if (!Has(s, U::Outposts)) return "Outposts not unlocked"; if (i < 0 || i >= int(s.sites.size())) return "No rock"; const auto& t = s.sites[i]; if (t.outpost) return "Already settled"; if (t.mark) return "Rosa wants this one left as it is"; if (t.named >= 0) return "Nobody puts a rig on a named rock"; if (t.sold >= 0) return "You sold this one"; if (t.heard < 4) return "Sound it four times first"; if (int(s.outposts.size()) >= MaxOutposts) return "All six outposts are in use";
	if (s.cash < RigCost) return "Not enough credits"; if (s.store[int(Item::Frame)] < 3) return "Needs 3 frames"; if (s.store[int(Item::Motor)] < 1) return "Needs a motor"; return nullptr;
}
bool Settle(State& s, int i) { if (CanSettle(s, i)) return false; s.cash -= RigCost; s.store[int(Item::Frame)] -= 3; s.store[int(Item::Motor)] -= 1; s.sites[i].outpost = true; s.outposts.push_back({i}); return true; }
bool MendRig(State& s, int i) { if (i < 0 || i >= int(s.outposts.size())) return false; auto& o = s.outposts[size_t(i)]; const double cost = (1 - o.health) * RigMend; if (cost <= 0 || s.cash < cost) return false; s.cash -= cost; o.health = 1; return true; }
bool Recall(State& s, int i) {  // the rig comes home with what it holds, as far as there is room. The hut and the drilling are lost, the parts are not
	if (i < 0 || i >= int(s.outposts.size())) return false; auto& o = s.outposts[size_t(i)]; const double room = std::max(0., StoreCap(s) - Stored(s)), k = o.stored > 0 ? std::min(1., room / o.stored) : 0; for (int q = 0; q < NRaw; q++) { s.store[q] += o.ore[q] * k; s.mined[q] += o.ore[q] * k; }
	s.store[int(Item::Frame)] += 3; s.store[int(Item::Motor)] += 1; s.sites[size_t(o.site)].outpost = false; s.outposts.erase(s.outposts.begin() + i); return true;
}
bool Shield(State& s, int i) { auto& o = s.outposts[i]; if (o.shields >= (Has(s, U::OutpostArmour) ? 6 : 3) || s.cash < ShieldCost || s.store[int(Item::Steel)] < 2) return false; s.cash -= ShieldCost; s.store[int(Item::Steel)] -= 2; o.shields++; return true; }
double Collect(State& s, int i) { auto& o = s.outposts[i]; double room = std::max(0., HoldCap(s) - Load(s)), n = 0; for (int k = NRaw - 1; k >= 0; k--) { double q = std::min(room, o.ore[k]); o.ore[k] -= q; s.hold[k] += q; s.mined[k] += q; room -= q; n += q; } o.stored -= n; return n; }
static void Work(State& s, Outpost& o, double dt) {
	if (Has(s, U::OutpostHauler)) {  // the hauler takes a fitter along, and it calls at a rig whether that is working or not
		o.health = std::min(1., o.health + .01 * dt); if (o.stored > 8 && StoreCap(s) - Stored(s) > o.stored) for (int k = 0; k < NRaw; k++) { s.store[k] += o.ore[k]; s.mined[k] += o.ore[k]; o.ore[k] = 0; if (k == NRaw - 1) o.stored = 0; }
	}
	auto& t = s.sites[o.site]; if (o.health < .35 || t.tonnes <= 0) return; double q = std::min({(Fitted(s, 5, 1) ? .16 : .12) * dt, t.tonnes, RigCap * (Fitted(s, 5, 1) ? 4. / 3 : 1) - o.stored}); if (q > 0) {
		t.tonnes -= q; const auto& d = Rocks[int(t.rock)]; for (int k = 1; k < 5; k++) { double x = d.mix[k] * q * GradeYield[int(t.grade)] * DroneYield; o.ore[k] += x; o.stored += x; }
		if (t.left > 0) { double v = std::min(t.left, t.left * .02 * dt); t.left -= v; v *= Items[int(t.vein)].tier >= Tier::VeryRare ? .3 : DroneYield; o.ore[int(t.vein)] += v; o.stored += v; } }  // a rig is clumsy with the rarest veins: those are worth your own hands
	s.wake += .01 * dt;
}
// ---------------------------------------------------------------- trouble: always forecast, never fatal
double Warning(const State& s) { double w = 5; for (const auto& m : s.yard) if (m.type == M::Watch && m.health > .3) { w = 10; break; } return w; }
static void Say(State& s, const std::string& t) { s.news.push_back({t, s.hours}); if (s.news.size() > 40) s.news.erase(s.news.begin()); }
bool Mend(State& s, int i) { auto& m = s.yard[i]; double need = (1 - m.health) * 1.5; if (need <= 0 || s.store[int(Item::Steel)] + 1e-9 < std::min(need, .1)) { if (need > 0 && s.cash > need * 1500) { s.cash -= need * 1500; m.health = 1; return true; } return false; } double q = std::min(need, s.store[int(Item::Steel)]); s.store[int(Item::Steel)] -= q; m.health = std::min(1., m.health + q / 1.5); return true; }
bool SetClock(State& s, int i, double c) { if (!Has(s, U::Overdrive) || i < 0 || i >= int(s.yard.size())) return false; s.yard[i].clock = std::clamp(c, .25, 2.); return true; }
// The crew and the impact simulation trace the same lanes. No random
// numbers are consumed to draw the warning or change the assignment.
static int FirstInLane(const State& s, int lane) {
 const int side = s.threatSide;
 int best = -1, distance = 999;
 for (int i=0; i<int(s.yard.size()); ++i) {
  const auto& m = s.yard[i];
  if (m.type == M::Wall && m.health < .05) continue;
  int w,h;
  Size(m,w,h);
  if (side < 2 ? lane < m.y || lane >= m.y+h : lane < m.x || lane >= m.x+w) continue;
  const int d = side == 0 ? m.x : side == 1 ? YardW-m.x-w : side == 2 ? m.y : YardH-m.y-h;
  if (d < distance) { best = i; distance = d; }
 }
 return best;
}
std::array<int,2> ExposedMachines(const State& s) {
 std::array<int,2> picks{-1,-1};
 if (s.threat != Threat::Stream) return picks;
 std::array<int,YardW*YardH> lanes{};
 for (int lane=0; lane<(s.threatSide < 2 ? YardH : YardW); ++lane) {
  const int i = FirstInLane(s,lane);
  if (i >= 0 && i < int(lanes.size())) ++lanes[i];
 }
 double best = -1, next = -1;
 for (int i=0; i<int(s.yard.size()) && i<int(lanes.size()); ++i) {
  const auto& m = s.yard[i];
  if (!lanes[i] || m.type == M::Wall || m.health <= .1) continue;
  const double score = lanes[i] * (1 + Machines[int(m.type)].credits);
  if (score > best) { next = best; picks[1] = picks[0]; best = score; picks[0] = i; }
  else if (score > next) { next = score; picks[1] = i; }
 }
 return picks;
}
bool Brace(State& s, int index) {
 if (index < 0 || s.braceCell >= 0 || !s.book.home) return false;
 const auto picks = ExposedMachines(s);
 if (index != picks[0] && index != picks[1]) return false;
 const auto& m = s.yard[index];
 s.braceCell = m.y * YardW + m.x;
 return true;
}
void Strike(State& s) {
 const int braced = s.braceCell;
 s.braceCell = -1;
	double z = s.threatSize; int side = s.threatSide; char b[160];
	if (s.threat == Threat::Stream) {
		int n = int(3 + 5 * z), hit = 0, held = 0;
  const char* saved = nullptr;
		for (int k = 0; k < n; k++) {
			const int best = FirstInLane(s,int(Rand(s) * (side < 2 ? YardH : YardW)));
   if (best < 0) continue; auto& m = s.yard[best]; if (m.type == M::Wall) { m.health = std::max(0., m.health - .12); held++; continue; } bool net = false; for (auto& o : s.yard) if (o.type == M::Net && o.health > .3 && Touch(o, m, 4) && Rand(s) < .6) { o.health -= .06; net = true; break; } if (net) { held++; continue; }
   if (!saved && braced == m.y * YardW + m.x) {
    saved = Machines[int(m.type)].name;
    ++held;
    continue;
   }
   m.health = std::max(.1, m.health - .3); hit++;
		}
		s.struck += hit; s.stopped += held;
  if (saved) std::snprintf(b,160,"The plate took a hit at the %s. %d got through.",saved,hit);
  else if (braced >= 0) std::snprintf(b,160,"The plate went untouched. %d hits elsewhere.",hit);
  else std::snprintf(b,160,"Debris stream passed: %d held, %d got through",held,hit);
  Say(s,b);
	} else if (s.threat == Threat::Storm) {
		if (Has(s, U::StormCellar)) { for (auto& t : s.sites) t.heard = std::max(t.heard, 2); Say(s, "The flare lit up the rocks. You can see how rare every vein is"); }
		bool vault = false; for (auto& m : s.yard) vault |= m.type == M::Vault && m.health > .3; int n = 0; if (!vault && !s.shut) for (auto& m : s.yard) if (Machines[int(m.type)].circuits > 0) { m.health = std::max(.2, m.health - .22 * z); n++; } Say(s, vault ? "Solar storm passed. The vault held" : s.shut ? "Solar storm passed over a dark yard" : n ? "Solar storm burned out some electronics" : "Solar storm passed");
	} else if (s.threat == Threat::Dust) { s.dust = 8 + 8 * z; Say(s, "Dust front: panels and radiators are fouled where no fence reaches"); }
	else if (s.threat == Threat::Skimmers && Has(s, U::ColdRunning)) Say(s, "Skimmers went by. There was no warm trail to follow");
	else if (s.threat == Threat::Skimmers) {
		for (size_t i = 0; i < s.yard.size(); i++) if (s.yard[i].type == M::Decoy && s.yard[i].health > .5) { s.yard[i].health = .3; Say(s, "Skimmers took the decoy"); s.threat = Threat::None; return; }
		double f = std::min(.18, .10 * z); for (auto& m : s.yard) if (m.type == M::Watch && m.health > .3) f *= .5; int best = -1; double bv = 0; for (int i = 1; i < int(Item::Frame); i++) if (s.store[i] * Items[i].price > bv) { bv = s.store[i] * Items[i].price; best = i; }
		if (best < 0) Say(s, "Skimmers found nothing worth taking"); else { double q = s.store[best] * f; s.store[best] -= q; s.stolen += q * Items[best].price; std::snprintf(b, 160, "Skimmers lifted %.1f t of %s", q, Items[best].name); Say(s, b); }
	}
	for (auto& o : s.outposts) if (s.threat == Threat::Stream || s.threat == Threat::Storm) { double p = .30 * z * Zones[s.sites[o.site].zone].risk * std::pow(.55, o.shields); if (Rand(s) < p) { o.health = std::max(0., o.health - .4); Say(s, "An outpost took damage"); } }
	s.threat = Threat::None;
}
static void Trouble(State& s, double dt) {
	s.wake *= std::exp(-dt / 60); s.dust = std::max(0., s.dust - dt);
	if (s.threat == Threat::None && s.hours > s.threatAt - Warning(s)) {
		double k = Rand(s); bool young = s.phase == 0; s.threat = k < (young ? .7 : .42) ? Threat::Stream : k < (young ? .85 : .62) ? Threat::Dust : k < (young ? 1.1 : .80) ? Threat::Skimmers : Threat::Storm; s.threatSide = int(Rand(s) * 4); s.threatSize = .5 + std::min(1.5, s.wake / 6) + .15 * s.phase; if (s.threatAt < s.hours) s.threatAt = s.hours + Warning(s);
		static const char* from[] = {"west", "east", "north", "south"}; char b[120]; std::snprintf(b, 120, "%s in %.0f h%s%s", ThreatNames[int(s.threat)], s.threatAt - s.hours, s.threat == Threat::Stream ? " from the " : "", s.threat == Threat::Stream ? from[s.threatSide] : ""); Say(s, b);
	}
	if (s.threat != Threat::None && s.hours >= s.threatAt) { Strike(s); s.threatAt = s.hours + 30 + 35 * Rand(s); }
}
// ---------------------------------------------------------------- what to do next
std::vector<Goal> Goals(const State& s) {
	std::vector<Goal> g; if (s.phase < NPhases) { double a = 0, n = 0; for (int k = 0; k < 4; k++) if (Phases[s.phase].need[k].n > 0) { auto q = Phases[s.phase].need[k]; a += std::min(1., (s.given[k] + s.store[int(q.item)]) / q.n); n++; } g.push_back({std::string("Charter: ") + Phases[s.phase].name, a / n}); }
	for (int i = 0; i < NUnlocks; i++) { const auto& d = Unlocks[i]; if (s.has[i] || !d.playable || (d.need1 >= 0 && !s.has[d.need1]) || (d.need2 >= 0 && !s.has[d.need2])) continue; double p = std::min(1., s.cash / backers::Credits(s,U(i))), n = 1; if (d.parts > 0) { p += std::min(1., s.store[int(d.part)] / d.parts); n++; } if (d.rank > 0) { p += std::min(1., s.know[int(d.rock)] / (8. * d.rank * d.rank)); n++; } g.push_back({std::string("Unlock: ") + d.name, p / n}); }
	if (s.phase > 0 && s.sails < NSails) { double a = 0, n = 0; for (int k = 0; k < 4; k++) { auto q = SailNeed(s.sails)[k]; if (q.n > 0) { a += std::min(1., (s.sailGiven[k] + s.store[int(q.item)]) / q.n); n++; } } g.push_back({"Awning: lead sail " + std::to_string(s.sails + 1), a / n * .97}); }
	if (Has(s, U::Works)) for (int w = 0; w < NWorks; w++) if (Stage(s, w) < NStages) { double a = 0, n = 0; for (int k = 0; k < 4; k++) { auto q = Works_[w].stages[Stage(s, w)].need[k]; if (q.n > 0) { a += std::min(1., (s.works[w].given[k] + s.store[int(q.item)]) / q.n); n++; } } g.push_back({std::string("Works: ") + Works_[w].name, a / n * .96}); }
	for (const auto& c : s.board) g.push_back({std::string("Contract: ") + Items[int(c.item)].name, std::min(1., s.store[int(c.item)] / c.n) * .98}); std::stable_sort(g.begin(), g.end(), [](const Goal& a, const Goal& b) { return a.progress > b.progress; }); return g;
}
int Marked(const State& s, int n) { for (int i = 0; i < int(s.sites.size()); i++) if (s.sites[i].mark == n) return i; return -1; }
std::string Called(const Site& t) { return t.named >= 0 && t.named < NNamed ? std::string(Named[t.named].name) : t.mark ? "Number " + std::to_string(t.mark) : t.saved ? std::string(Rocks[int(t.rock)].name) : std::string("Unknown rock"); }
// ---------------------------------------------------------------- what to do next: start from the thing wanted and walk back to the first gap
std::string Lower(const char* n) { std::string t = n; if (t.size() > 1 && !(t[1] >= 'A' && t[1] <= 'Z')) t[0] = char(std::tolower(t[0])); return t; }
static std::string Amount(double n) { char b[32]; std::snprintf(b, 32, n < 10 && std::abs(n - std::round(n)) > .05 ? "%.1f" : "%.0f", n < 10 ? n : std::ceil(n - 1e-6)); return b; }
static std::string Much(Item i, double n) { return Amount(n) + (int(i) < int(Item::Frame) ? " t of " : " ") + Lower(Items[int(i)].name) + (int(i) >= int(Item::Frame) && n > 1.01 && i != Item::Relief ? "s" : ""); }
static std::string Fit(const State& s, int x) {
	const auto& d = Unlocks[x]; for (int n : {d.need1, d.need2}) if (n >= 0 && !s.has[n]) return Fit(s, n); const std::string a = std::string("Fit ") + Lower(d.name) + " in the workshop";
	if (d.rank > Rank(s, d.rock)) return a + ". First crack more " + Lower(Rocks[int(d.rock)].name) + " rock to learn how it breaks."; if (s.store[int(d.part)] < d.parts) return a + ". It takes " + Much(d.part, d.parts) + (int(d.part) < NRaw ? ", so bring that home first." : ", which you can make or buy."); if (s.cash < backers::Credits(s,U(x))) return a + ". It costs " + Amount(backers::Credits(s,U(x))) + " cr, so sell what you do not need first."; return a + ".";
}
static std::string Make(const State& s, Item want, int deep) {
	const int w = int(want); if (w < NRaw) { if (w == 0) return "Bring home waste rock. Any rock gives it."; int best = 0; double b = -1; for (int r = 0; r < NRocks; r++) { const double v = w < 5 ? Rocks[r].mix[w] : Rocks[r].veins[w - 5]; if (v > b) { b = v; best = r; } } int z = 0; if (w >= 5) while (z < NZones - 1 && Zones[z].tier[int(Items[w].tier)] <= .055) z++;
		return "Bring home " + Lower(Items[w].name) + ". " + Rocks[best].name + (best == int(Rock::Rubble) ? "s" : " rock") + (w < 5 ? " holds the most of it" : best == int(Rock::Rubble) ? " may hold a vein" : " is the likeliest to hold a vein") + (z ? std::string(", from ") + (Zones[z].name[0] == 'T' ? "the" + std::string(Zones[z].name + 3) : Zones[z].name) + " outward." : "."); }
	int r = -1; for (int i = 0; i < FirstAlt && r < 0; i++) if (Recipes[i].out == want) r = i; if (r < 0 || deep > 6) return ""; const M at = Recipes[r].at; const std::string mn = Lower(Machines[int(at)].name);
	if (!Allowed(s, at)) for (int x = 0; x < NUnlocks; x++) if (!s.has[x]) { State t = s; t.has[x] = true; if (Allowed(t, at)) return Fit(s, x); }
	const Machine* on = nullptr; bool any = false; for (auto& m : s.yard) if (m.type == at) { any = true; if (m.recipe >= 0 && Recipes[m.recipe].out == want) on = &m; } const bool an = std::strchr("aeiou", mn[0]);
	if (!any) { const auto& d = Machines[int(at)]; if (s.store[int(Item::Frame)] < d.frames) return deep ? "The " + mn + " needs " + Much(Item::Frame, d.frames) + " to build." : Make(s, Item::Frame, deep + 1); return std::string("Build ") + (an ? "an " : "a ") + mn + " on the deck, touching the belt."; }
	if (!on) return "Tell the " + mn + " to make " + Lower(Items[w].name) + ". Pick it on the deck."; if (!on->has) for (auto q : Recipes[on->recipe].in) if (q.n > 0 && s.store[int(q.item)] < q.n) return Make(s, q.item, deep + 1);
	if (*on->why && on->rate <= 0) return "The " + mn + " has stopped. " + on->why + "."; return "";
}
static std::string LeadFor(const State& s, const std::array<Stack, 4>& need, const std::array<double, 4>& given, const std::string& page, const std::string& done) {
	std::string wait; for (int k = 0; k < 4; k++) { const Stack q = need[k]; const double left = q.n - given[k]; if (q.n <= 0 || left < 1e-6) continue;
		if (s.store[int(q.item)] + 1e-6 >= left) { if (wait.empty()) wait = "Hand over " + Much(q.item, left) + " on the " + page + " page."; continue; }
		const std::string t = Make(s, q.item, 0); if (!t.empty()) return "For the " + Lower(Items[int(q.item)].name) + ": " + (t.compare(0, 6, "Build ") && t.compare(0, 4, "Fit ") && t.compare(0, 5, "Tell ") && t.compare(0, 6, "Bring ") ? t : char(std::tolower(t[0])) + t.substr(1)); if (wait.empty()) wait = "The yard is making " + Lower(Items[int(q.item)].name) + ". It needs " + Much(q.item, left) + " in all."; }
	return wait.empty() ? done : wait;
}
std::string Lead(const State& s, bool sail) {
	if (sail ? s.sails >= NSails : s.phase >= NPhases) return "";
	if (!sail && s.queueOrder && !PhaseReady(s)) {
  const auto missing = OrderShortfall(s);
  for (int k = 0; k < 4; ++k) {
   const auto q = Phases[s.phase].need[k];
   if (q.n > s.given[k] + 1e-6 && s.store[int(q.item)] >= q.n - s.given[k])
    return "Deliver " + Much(q.item, q.n - s.given[k]) + " under Charter, To build.";
  }
  for (int k = 0; k < FirstAlt; ++k) {
   const auto& r = Recipes[k];
   if (missing[int(r.out)] <= 1e-6) continue;
   if (std::none_of(s.yard.begin(), s.yard.end(), [&](const Machine& m) { return m.type == r.at; }))
    return "For " + Lower(Items[int(r.out)].name) + ", " + (Allowed(s,r.at) ? "build" : "unlock") + " the " + Lower(Machines[int(r.at)].name) + ".";
  }
  for (int i = 1; i < NRaw; ++i) if (missing[i] > 1e-6)
   return "Bring back " + Much(Item(i), missing[i]) + " for the charter queue.";
  return "Check the deck for stalled machines. Deliver finished batches under Charter.";
 }
 return sail ? LeadFor(s, SailNeed(s.sails), s.sailGiven, "Awning", "Everything is in. Send the sail.") : LeadFor(s, Phases[s.phase].need, s.given, "charter", "Everything is in. Finish it on the charter page.");
}
std::string LeadWork(const State& s, int w) {
	if (w < 0 || w >= NWorks || Stage(s, w) >= NStages) return "";
	const auto t = LeadFor(s, Works_[w].stages[Stage(s, w)].need, s.works[w].given, "Works", "Everything is in. Raise the stage."); if (t.compare(0, 5, "Hand ")) return t;
	for (int k = 0; k < 4; k++) if (s.store[int(Works_[w].stages[Stage(s, w)].need[k].item)] > 0 && WorkRoom(s, w, k) > 0) return t;
	for (int k = 0; k < 4; k++) if (const char* why = WorkWhy(s, w, k)) return std::string(why) + ".";
	return t;
}
// ---------------------------------------------------------------- the Tern sells what she hears
const char* CanSurvey(const State& s, int i) {
	if (!Owns(s, 3)) return "Only the Tern's crew can sell a survey"; if (s.ship != 3) return "Bring the Tern"; if (i < 0 || i >= int(s.sites.size())) return "No rock"; const auto& t = s.sites[i];
	if (t.sold >= 0) return "Already sold"; if (t.outpost) return "Your rig is on it"; if (t.mark || t.named >= 0) return "Everybody knows that one"; if (t.tonnes < 12) return "Not enough rock left"; if (t.heard < 4) return "Sound it four times first"; return nullptr;
}
double SurveyPay(const State& s, const Site& t) { return s.surveyDemand * (SurveyBase * Zones[t.zone].risk + (t.vein == Item::Rock ? 0 : std::min(SurveyMost, t.left * Items[int(t.vein)].price * SurveyShare))); }
double SellSurvey(State& s, int i) {  // the vein goes with the map
	if (CanSurvey(s, i)) return 0; auto& t = s.sites[i]; const double v = SurveyPay(s, t); Earn(s, v); t.sold = s.hours; t.left = 0; s.surveys++; s.surveyPaid += v; s.surveyDemand = std::max(.1, s.surveyDemand * (1 - SurveyFall)); return v;
}
// ---------------------------------------------------------------- second yard, depots, barges: everything late that runs by the hour
bool SetLine(State& s, int r) {
	if (!Has(s, U::SecondYard) || r >= NRecipes || (r >= 0 && (!Allowed(s, Recipes[r].at) || !RecipeAllowed(s, r))) || r == s.line) return false;
	if (s.lineHas) for (auto q : Recipes[s.line].in) s.store[int(q.item)] += q.n;
	s.lineHas = false; s.lineDone = 0; s.lineWait = s.line < 0 ? 0 : LineRetool; s.line = r < 0 ? -1 : r; return true;
}
static void Late(State& s, double dt) {
	s.surveyDemand = std::min(1., s.surveyDemand + SurveyBack * dt);
	if (auto& a = s.attempt; a.named >= 0 && a.clock >= 0 && !a.over) { a.clock += dt; if (Named[a.named].twist == Twist::Clock && a.clock > ClockHours) a.over = true; }
	if (s.vapour > 0 && s.ship == int(Hull_::Pelican)) { const double v = std::min({s.vapour, StillRate * dt, (TankCap(s) - s.fuel) / VapourYield}); if (v > 0) { s.vapour -= v; s.fuel += v * VapourYield; } }
	if (Stage(s, 2)) { const double room = std::max(0., StoreCap(s) - Stored(s)), want = 12. * Stage(s, 2) - s.store[int(Item::Ice)]; if (want > 0) s.store[int(Item::Ice)] += std::min({want, room, .06 * Stage(s, 2) * dt}); }
	if (s.line < 0 || !Has(s, U::SecondYard)) return;
	const auto& r = Recipes[s.line]; const double go = std::max(0., dt - s.lineWait); s.lineWait = std::max(0., s.lineWait - dt); if (go <= 0) return;
	auto take = [&]() {
  for (auto input : r.in) if (input.n > 0) {
   const int i = int(input.item);
   const double keep = std::max(s.keep[i], ReservedStock(s,input.item));
   if (s.store[i] - keep + 1e-8 < input.n) return false;
  }
  if (!StartBatch(s,r)) return false;
  for (auto input : r.in) if (input.n > 0) {
   const int i = int(input.item);
   s.store[i] = std::max({s.store[i], s.keep[i], ReservedStock(s,input.item)});
  }
  return true;
 };
	if (!s.lineHas) s.lineHas = take(); if (!s.lineHas) return; s.lineDone += go * LineRate / r.hours;
	while (s.lineDone >= 1 && s.lineHas) { s.lineDone -= 1; s.store[int(r.out)] += r.n; s.made[int(r.out)] += r.n; backers::Meter(s,r.n * Items[int(r.out)].price); s.lineHas = take(); } if (!s.lineHas) s.lineDone = 0;
}
double Tender(State& s, int i) {
	if (!Has(s, U::Depots) || i < 0 || i >= int(s.outposts.size())) return 0; auto& o = s.outposts[i]; const double all = Load(s), f = all > 0 ? std::min(1., std::max(0., DepotCap - o.stored) / all) : 0;
	if (f == 1 && !s.sampleDelivered) s.sampleMark = 0;
 for (int k = 0; k < NRaw; k++) { const double q = s.hold[k] * f; s.hold[k] -= q; o.ore[k] += q; o.stored += q; s.mined[k] -= q; }  // Collect and the haulers count it again when it moves on
	const double v = std::max(0., std::min(TankCap(s) - s.fuel, s.store[int(Item::Propellant)])); s.fuel += v; s.store[int(Item::Propellant)] -= v; return all * f;
}
// ---------------------------------------------------------------- who gets the water, and the Works
void Settle_(State& s, int water) { if (s.water || water < 1 || water > 3) return; s.water = water; Fresh(s); s.waterAt = s.hours; for (auto& c : s.board) c.reward = std::round(c.reward * Water(s).contract / 50) * 50; Post(s); }
double BargeWait(const State& s) { const double t = std::fmod(s.hours, BargeEvery); return t < BargeOpen ? 0 : BargeEvery - t; }
double WorkRoom(const State& s, int w, int k) {
	if (!Has(s, U::Works) || w < 0 || w >= NWorks || k < 0 || k > 3 || Stage(s, w) >= NStages) return 0;
	const auto& d = Works_[w]; const auto& need = d.stages[Stage(s, w)].need; const auto& given = s.works[w].given; const double left = need[k].n - given[k]; if (need[k].n <= 0 || left < 1e-9) return 0;
	switch (d.supply) {
	case Supply::Lots: return s.store[int(need[k].item)] + 1e-9 >= std::min(left, need[k].n * LotShare) ? left : 0;
	case Supply::Braid: { double low = 1; for (int j = 0; j < 4; j++) if (need[j].n > 0 && j != k) low = std::min(low, given[j] / need[j].n); return std::clamp((low + BraidLead) * need[k].n - given[k], 0., left); }
	case Supply::Window: return BargeWait(s) > 0 ? 0 : left;
	case Supply::Order: for (int j = 0; j < k; j++) if (need[j].n - given[j] > 1e-6) return 0; return left;
	case Supply::Clean: return s.streak >= CleanRun ? left : 0;
	}
	return left;
}
const char* WorkWhy(const State& s, int w, int k) {
	if (!Has(s, U::Works) || w < 0 || w >= NWorks || k < 0 || k > 3 || Stage(s, w) >= NStages) return nullptr; const auto q = Works_[w].stages[Stage(s, w)].need[k]; if (q.n - s.works[w].given[k] < 1e-6 || WorkRoom(s, w, k) > 1e-6) return nullptr;
	switch (Works_[w].supply) { case Supply::Lots: return "Wait until you have a quarter of the order in store"; case Supply::Braid: return "This strand is too far ahead. Bring the others up"; case Supply::Window: return "The barge has sailed. Load the next one"; case Supply::Order: return "The line above goes in first"; case Supply::Clean: return "Come back on a run of five clean splits"; } return nullptr;
}
bool GiveWork(State& s, int w, int k, double n) {
	const double room = WorkRoom(s, w, k); if (room <= 0) return false; const auto q = Works_[w].stages[Stage(s, w)].need[k]; if (Works_[w].supply == Supply::Lots) n = std::max(n, std::min(room, q.n * LotShare));
	n = std::min({n, room, s.store[int(q.item)]}); if (n <= 1e-9) return false; s.store[int(q.item)] -= n; s.works[w].given[k] += n; s.supplied += n * Items[int(q.item)].price; return true;
}
bool WorkReady(const State& s, int w) { if (!Has(s, U::Works) || w < 0 || w >= NWorks || Stage(s, w) >= NStages) return false; for (int k = 0; k < 4; k++) if (s.works[w].given[k] + 1e-6 < Works_[w].stages[Stage(s, w)].need[k].n) return false; return true; }
double WorkReward(int w, int stage) { double t = 0; if (w >= 0 && w < NWorks && stage >= 0 && stage < NStages) for (auto q : Works_[w].stages[stage].need) t += q.n * Items[int(q.item)].price; return t * WorkPay; }
bool RaiseWork(State& s, int w) { if (!WorkReady(s, w)) return false; auto& x = s.works[w]; Earn(s, WorkReward(w, x.stage)); s.news.push_back({std::string(Works_[w].name) + ": " + Lower(Works_[w].stages[x.stage].name) + " finished", s.hours}); x.stage++; Fresh(s); x.given.fill(0); WriteUp(s); return true; }
// ---------------------------------------------------------------- named rocks
int Rumour(State& s) { for (int z = 0; z <= std::min(s.phase, NZones - 1); z++) for (int i = 0; i < NNamed; i++) if (Named[i].zone == z && !s.heardOf[i]) { s.heardOf[i] = true; s.news.push_back({std::string("Word of a rock they call ") + Named[i].name, s.hours}); return i; } return -1; }
const char* CanTry(const State& s, int i) {
	if (i < 0 || i >= NNamed || !s.heardOf[i]) return "Nobody has told you about it"; if (Named[i].zone > s.phase) return "Its region is not open yet"; if (Named[i].twist == Twist::SmallHands && s.ship) return "Only the Wren fits in there"; if (Rocks[int(Named[i].rock)].spin > 0 && !Has(s, U::SpinMatch)) return "You need spin match for this one"; return nullptr;
}
int Try(State& s, int i) {
	if (CanTry(s, i)) return -1; const auto& d = Named[i]; int at = -1; for (int k = 0; k < int(s.sites.size()); k++) if (s.sites[k].named == i) at = k;
	s.attempt = Attempt{}; s.attempt.named = i; s.attempt.again = at >= 0; s.attempt.tonnes = d.tonnes; s.attempt.vein = d.left;
	Site t{d.rock, d.zone, Grade::Normal, 0, 0, 0, d.radius, d.tonnes, d.vein, d.left}; t.named = i; t.saved = true; if (at >= 0) { t.x = s.sites[at].x; t.y = s.sites[at].y; t.z = s.sites[at].z; s.sites[at] = t; return at; }
	const uint32_t was = s.rng; s.rng = 0x9E3779B9u * uint32_t(i + 7) | 1u;  // the same place in every game, clear of the rocks already there
	for (int k = 0; k < 40; k++) { const Spot p = Place(s, d.zone); t.x = p.x; t.y = p.y; t.z = p.z; bool clear = true; for (auto& o : s.sites) clear &= std::hypot(o.x - t.x, o.y - t.y, o.z - t.z) > 260; if (clear) break; }
	s.rng = was; s.sites.push_back(t); return int(s.sites.size()) - 1;
}
double Score(const State& s) {
	const auto& a = s.attempt; if (a.named < 0) return 0;
	switch (Named[a.named].measure) { case Measure::Share: return 100 * a.clean / a.tonnes; case Measure::Vein: return a.vein > 0 ? std::min(100., 100 * a.kept / a.vein) : 0; case Measure::Run: return a.run; case Measure::Pace: return a.clean >= 10 ? a.clean / std::max(PaceHours, a.clock) : 0; } return 0;
}
static void Scored(State& s, double t, bool clean) {  // the record is written as it is made, so nothing is lost by leaving
	auto& a = s.attempt; if (a.over) return; const auto& d = Named[a.named]; if (a.clock < 0) a.clock = 0; a.run = clean ? a.run + 1 : 0; if (clean) a.clean += t; if (!clean && d.twist == Twist::OneChance) a.over = true;
	const double was = s.best[a.named], now = Score(s); if (now <= was) return; s.best[a.named] = now;
	if (was < d.target && now >= d.target) { Earn(s, NamedPay * (d.zone + 1)); s.know[int(d.rock)] += 20; s.news.push_back({std::string(d.name) + ": you beat the mark", s.hours}); Fresh(s); WriteUp(s); }
}
// ---------------------------------------------------------------- finds, callers and builds
constexpr double Calm = 75, CalmAsk = 72, FirstFind = 24;  // hours in the yard, which are minutes at the stick
static void Perks(State& s) {
	s.perks.fill(0); s.runs.fill(0); auto add = [&](const Gain& g) { if (g.perk == Perk::None) return; if (g.perk == Perk::Machine) s.runs[size_t(g.what)] += g.by; else s.perks[size_t(g.perk)] += g.by; };
	for (int i = 0; i < NLife; i++) if (s.life[i] >= 4) add(Life[i].ways[s.life[i] - 4].gain); for (int i = 0; i < NHouses; i++) if (s.house[size_t(i)] >= 6) add(Houses[i].gain); if (s.bonus) for (const auto& b : Bonuses) if (int(b.gain.perk) == s.bonus) add(b.gain);
}
std::string Says(const State& s, const Gain& g, bool had, bool total) {
	char b[160]; const double by = g.by, more = had ? 0 : by, all = Has_(s, g.perk) + more; const auto num = [&](const char* f, double v) { char c[160]; std::snprintf(c, 160, f, v); return std::string(c); }; const auto say = [&](std::string t, const std::string& now) { return t + (total ? now : "") + "."; }; const std::string sum = all > by + 1e-6 ? num(", %.0f%% in all", all * 100) : "";
	switch (g.perk) {
	case Perk::Hold: return say(num("Hold takes %.3g t more", by), num(", now %.4g t", HoldCap(s) + more));
	case Perk::Store: return say(num("Store takes %.0f t more", by), num(", now %.0f t", StoreCap(s) + more));
	case Perk::Fuel: { State q = s; q.perks[size_t(Perk::Fuel)] += more; return say(num("Dock propellant %.0f cr a tonne cheaper", by), num(", now %.0f cr", FuelPrice(q))); }
	case Perk::Insulation: return say(num("Ice boils off %.0f%% slower", by * 100), sum);
	case Perk::Cool: return say(num("Cutter cools %.0f%% faster", by * 100), sum); case Perk::Ear: return say(num("Knocks read %.0f%% closer", by * 100), sum);
	case Perk::Orders: return say(num("Orders pay %.0f%% more", by * 100), sum); case Perk::Crew: return say(num("Every machine %.0f%% faster", by * 100), sum);
	case Perk::Machine: { const std::string n = std::string(Machines[int(g.what)].name) + num(" %.0f%% faster", by * 100); if (!total) return n + "."; double day = 0; int made = -1, have = 0; State q = s; q.runs[size_t(g.what)] += more;
		for (const auto& m : s.yard) if (m.type == g.what) { have++; if (m.recipe < 0) continue; const auto& r = Recipes[size_t(m.recipe)]; if (made < 0) made = int(r.out); if (int(r.out) == made) day += 24 / r.hours * r.n * m.clock * Pace(q, g.what); }
		if (!have) return n + ", once you have one."; if (made < 0) return n + ", once it is set to work."; std::snprintf(b, 160, made < int(Item::Frame) ? ", now up to %.3g t of %s a day." : ", now up to %.3g %ss a day.", day, Lower(Items[size_t(made)].name).c_str()); return n + b; }
	default: return ""; }
}
static bool Fair(const State& s, const LifeWay& w) { return w.task == LifeTask::There ? w.what <= s.phase : w.task != LifeTask::Bring || w.what < int(Item::RareEarth) || s.found[size_t(w.what)]; }  // nobody asks for what cannot be had yet
static bool Opened(const State& s, int i) {  // the nearest region first. When a near one has nothing left, somebody from further out has heard of the yard
	const auto& d = Life[i]; const auto free = [&](int k) { const auto& e = Life[k]; return !s.life[size_t(k)] && (e.after < 0 || s.life[size_t(e.after)] == 3 + e.way) && Fair(s, e.ways[0]) && Fair(s, e.ways[1]); };
	if (!free(i) || (d.sort == LifeSort::Build && !s.phase)) return false; if (d.zone <= s.phase) return true; for (int k = 0; k < NLife; k++) if (Life[k].sort == d.sort && Life[k].zone < d.zone && free(k)) return false; return true;
}
static uint32_t Shuffle(const State& s, int i) { uint32_t h = (uint32_t(i) + 11u) * 2654435761u ^ uint32_t(s.cracks) * 40503u; return h ^ h >> 13; }  // an order of its own, so that finds do not come out in the order of the table. Never the game's dice
int Waiting(const State& s, LifeSort k) { for (int i = 0; i < NLife; i++) if (s.life[i] == 1 && Life[i].sort == k) return i; return -1; }
int Turned(const State& s, LifeSort k) { int n = 0; for (int i = 0; i < NLife; i++) n += s.life[i] >= 4 && Life[i].sort == k; return n; }
std::vector<int> Offers(const State& s) { std::vector<int> v; if (LifeOn && s.crew.row < 0) for (int i = 0; i < NLife && v.size() < 3; i++) if (Life[i].sort == LifeSort::Build && Opened(s, i)) v.push_back(i); return v; }
static void Turn(State& s, int i) { const int w = s.life[i] - 2; s.life[i] = uint8_t(4 + w); Perks(s); if (Life[i].sort != LifeSort::Find) Fresh(s); /* a find was new when it turned up, not when it is put on the shelf */ s.news.push_back({Life[i].ways[w].seen, s.hours}); }
double Deliver(State&);
// ---------------------------------------------------------------- what never runs out (Strays.h)
// One number per save counts up. Each table is walked at its own pace, so the same two parts do not meet again for a long time.
static std::string Till(const State& s, const Gain& g) { std::string w = Says(s, g, false, false); w.pop_back(); return w + ", until the next count."; }
static std::string Of_(Item i, double n) { char b[24]; const bool parts = i >= Item::Frame; std::snprintf(b, 24, n < 10 && std::abs(n - std::round(n)) > .05 ? "%.1f" : "%.0f", parts ? std::ceil(n - 1e-6) : n); return std::string(b) + (parts ? " " : " t of ") + Lower(Items[int(i)].name) + (parts && n > 1.01 ? "s" : ""); }
static std::string Cap(std::string t) { t[0] = char(std::toupper(t[0])); return t; }
static std::string Cr(double v) { char b[32]; std::snprintf(b, 32, "%.0f", v); std::string t = b; for (int i = int(t.size()) - 3; i > 0; i -= 3) t.insert(size_t(i), ","); return t + " cr"; }
static std::string In(int zone) { return "in " + Lower(Zones[zone].name); }
static std::string Kinds(int rock) { const std::string k = Lower(Rocks[rock].name); return rock == int(Rock::Rubble) ? "rubble" : k + (rock == int(Rock::Monolith) || rock == int(Rock::Spinner) ? "s" : " rock"); }
static std::string Kind(int rock) { return Lower(Rocks[rock].name) + (rock == int(Rock::Rubble) || rock == int(Rock::Monolith) || rock == int(Rock::Spinner) ? "" : " rock"); }
static uint32_t Nth(const Extra& a) { const uint32_t k = a.seed / 7; return a.sort == Sort_::Freight ? k * 2 + (a.seed % 7 == 4) : k; }  // how many of its own kind came before it, so that each table is walked evenly
template <size_t N> static const char* Walk(const char* const (&t)[N], uint32_t n) { return t[n % N]; }
static double Lot(const State& s, int house, int step) { const auto& h = Houses[house]; const double most = std::max(h.base, HoldCap(s) * (h.wants <= Item::Silicate ? 1.5 : .3)); return std::round(std::min(h.base * (1 + .3 * step), most) * 2) / 2; }  // grows with every larger order, and with the ship
static double Worth_(const Extra& a) { return a.n * Items[a.item].price; }
static double Fee(const State& s, const Extra& a) { return std::round((2500 + 1500 * a.zone + 300 * std::min(10, s.house[size_t(a.house)])) / 100) * 100; }
static double Stake(const State& s) { return 6000 + 1000 * std::min(14, s.marks); }
Telling Spell(const State& s, const Extra& a) {
	Telling t; auto &x = t.ways[0], &y = t.ways[1]; const auto& h = Houses[a.house]; const std::string who = h.name; const uint32_t m = Nth(a); const std::string ship = a.sort == Sort_::People ? Walk(Crewed_, m) : Walk(Hulls_, m), here = std::string(Walk(Lies_, m + a.seed % 2)) + " " + In(a.zone) + ". "; char b[200];
	const auto grows = [&](double pay, int by) { return Cr(pay) + ", and " + (by > 1 ? "much larger" : "larger") + " orders from " + who + "."; }; const bool many = Item(a.item) >= Item::Frame && a.n > 1.01;
	switch (a.sort) {
	case Sort_::Freight: std::snprintf(b, 200, Walk(Ages_, m), a.years); t.name = ship; t.text = here + Walk(States_, m * 5) + " " + b + (many ? " There are " : " There is ") + Of_(Item(a.item), a.n) + " in the hold, and her number belongs to " + who + ".";
		x = {"Unload her", "What the lost ship carried is in store: " + Of_(Item(a.item), a.n) + ".", Of_(Item(a.item), a.n) + ", worth about " + Cr(Worth_(a)) + "."}; y = {"Report her with her load", Cap(who) + " came for the ship and paid " + Cr(Fee(s, a)) + ".", grows(Fee(s, a), 1)}; break;
	case Sort_::Log: std::snprintf(b, 200, Walk(Ages_, m), a.years); t.name = ship + " with a log"; t.text = here + b + " The last page has the position of an uncut " + Kind(a.rock) + " " + In(a.zone) + ", with " + Lower(Items[a.item].name) + " in it.";
		x = {"Put it on your chart", "The rock from the log is on your chart, " + In(a.zone) + ".", "A rich rock with " + Lower(Items[a.item].name) + " in it."}; y = {"Sell the position", Cap(who) + " bought the position for " + Cr(Fee(s, a)) + ".", grows(Fee(s, a), 1)}; break;
	case Sort_::People: t.name = ship + ", not empty"; t.text = here + Walk(Aboard_, m) + " They fly for " + who + ".";
		x = {"Put them up for a week", "They stayed a week, and showed you how they read " + Kinds(a.rock) + ".", "You learn as much about " + Kinds(a.rock) + " as from six clean splits."}; y = {"Fly them home", "They are home, and " + who + " paid the propellant.", grows(Fee(s, a) * .5, 2)}; break;
	case Sort_::Hulk: std::snprintf(b, 200, Walk(Ages_, m), a.years); t.name = ship + ", stripped"; t.text = here + Walk(Bare_, m) + " " + b + " The hull itself is sound steel, and " + who + " would take her as she is.";
		x = {"Cut her up", "The old hull has been cut up, and " + Of_(Item(a.item), a.n) + " is in store.", Of_(Item(a.item), a.n) + ", worth about " + Cr(Worth_(a)) + "."}; y = {"Tow her to them", Cap(who) + " has the hull, and means to fly her again.", grows(Fee(s, a), 1)}; break;
	case Sort_::Net: std::snprintf(b, 200, "%d", a.years); t.name = "A net for " + who; t.text = "It is tied to the rock " + In(a.zone) + ". Somebody left " + Of_(Item(a.item), a.n) + " here " + b + " years ago and did not come back for it. " + Walk(Nets_, m) + " The tag says it was meant for " + who + ".";
		x = {"Take it in", Of_(Item(a.item), a.n) + " from the old net is in store.", Of_(Item(a.item), a.n) + ", worth about " + Cr(Worth_(a)) + "."}; y = {"Send it on", Cap(who) + " has its ore, " + b + " years late, and paid the carriage.", grows(Fee(s, a), 1)}; break;
	case Sort_::Seam: { const std::string ore = Lower(Items[a.item].name); t.name = "A seam of " + ore; t.text = "The face you cut shows a seam of " + ore + ", " + (Items[a.item].tier >= Tier::Rare ? Walk(Thin_, m) : Walk(Wide_, m)) + ". " + Walk(Runs_, m);
		x = {"Follow it", "The rock with the rest of the seam is on your chart, " + In(a.zone) + ".", "A rich rock with " + ore + " in it."}; y = {"Sell the position", Cap(who) + " bought the position of the seam for " + Cr(Fee(s, a)) + ".", grows(Fee(s, a), 1)}; break; }
	case Sort_::Order: { const int k = s.house[size_t(a.house)]; t.name = "An order from " + who; const std::string ore = Lower(h.wants == Item::Silicate ? "Silicate" : Items[int(h.wants)].name);
		t.text = k == 0 ? Cap(who) + " has heard of the yard and would like to try your " + ore + "." : Cap(who) + " " + (a.years ? Walk(Thanks_, a.seed / 3) : k < 4 ? Walk(Again_, a.seed / 3 + uint32_t(k)) : Walk(Steady_, a.seed / 3 + uint32_t(k))) + " " + ore + ".";
		char up[60]; std::snprintf(up, 60, " It can use up to %g t.", a.more); t.text += up;
		x = {k ? "The same again" : "A small lot", Cap(who) + " has its " + Of_(h.wants, a.n) + ".", "Paid a quarter over list price.", LifeTask::Bring, int(h.wants), a.n}; y = {"A larger lot", Cap(who) + " has its " + Of_(h.wants, a.more) + ", and will ask for more next time.", "Paid two fifths over list price. The next order is larger.", LifeTask::Bring, int(h.wants), a.more}; break; }
	case Sort_::Mark: { const auto& r = Rivals[a.house]; const int n = int(a.n); const std::string row = std::to_string(n); t.name = std::string(r.name) + " has set a mark"; t.text = std::string(r.name) + ", " + r.where + ", has cut " + std::to_string(n - 1) + " in a row without a burst. " + r.says[a.seed / 15 % 3] + (s.book.row >= n ? " You have cut longer rows, but this one starts from nothing." : " Your longest is " + std::to_string(s.book.row) + ".");
		x = {"Cut " + row + " in a row", "You cut " + row + " in a row, and the mark is yours.", Cr(Stake(s)) + " from a wager between the yards.", LifeTask::Row, 0, a.n}; y = {std::to_string(int(a.more)) + " clean splits in " + Kinds(a.rock), "The bet is settled. You know " + Kinds(a.rock) + " better for it.", "No row needed, and you learn as much as from ten more.", LifeTask::Clean, a.rock, a.more}; break; }
	case Sort_::Count_: { const auto tons = [](double v) { std::string q = Cr(v); return q.substr(0, q.size() - 3) + " t"; }; const auto &p = Bonuses[a.seed % NBonuses], &q = Bonuses[(a.seed + 1 + a.seed / NBonuses % (NBonuses - 1)) % NBonuses]; t.name = "The count, year " + std::to_string(a.years);
		t.text = (a.more > 0 ? "The yard landed " + tons(a.n) + " this year, against " + tons(a.more) + " the year before. " : "The yard has landed " + tons(a.n) + " since you came. ") + "In all your time here, " + std::to_string(s.clean) + " of " + std::to_string(s.cracks) + " cuts were clean. There is money for one thing until the next count.";
		x = {p.name, p.seen, Till(s, p.gain)}; y = {q.name, q.seen, Till(s, q.gain)}; break; }
	default: break; } return t;
}
static bool CanFly(const State& s, int rock) { return Rocks[rock].spin <= 0 || Has(s, U::SpinMatch); }
static uint32_t Next(State& s) { if (!s.strays) s.strays = 1 + uint32_t(s.cracks) % 9973; return ++s.strays; }
static void Stray(State& s, int zone, int rock) {
	auto& a = s.found_; a = Extra(); a.seed = Next(s); static const Sort_ turn[] = {Sort_::Freight, Sort_::Seam, Sort_::People, Sort_::Net, Sort_::Freight, Sort_::Log, Sort_::Hulk}; a.sort = turn[a.seed % 7]; a.state = 1; a.zone = zone; a.house = int(a.seed * 5 % NHouses); a.years = 2 + int(a.seed * 11 % 37); a.rock = rock; const double k = 1 + .35 * zone;
	if (a.sort == Sort_::Freight) { const auto& f = Holds_[Nth(a) % (sizeof(Holds_) / sizeof(Holds_[0]))]; a.item = int(f.item); a.n = std::round(f.n * k * (f.item >= Item::Frame ? 1 : 2)) / (f.item >= Item::Frame ? 1 : 2); }
	if (a.sort == Sort_::Hulk) { a.item = int(Item::Steel); a.n = std::round(9 * k); }
	if (a.sort == Sort_::Net) { static const Item in[] = {Item::Chromite, Item::IronOre, Item::Sulfide, Item::Ice, Item::Ammonia, Item::Silicate, Item::CarbonOre}; a.item = int(in[Nth(a) % 7]); if (!s.found[size_t(a.item)]) a.item = int(Item::IronOre); a.n = Items[a.item].tier == Tier::Common ? std::round(8 * k) : std::round(3 * k) / 2; }
	if (a.sort == Sort_::Log || a.sort == Sort_::Seam) { for (int i = 0; i < NRocks; i++) { a.rock = int((a.seed + uint32_t(i)) % NRocks); if (CanFly(s, a.rock)) break; } double top = 0; for (int i = 0; i < 6; i++) { const double v = Rocks[a.rock].veins[size_t(i)] * Zones[zone].tier[int(Items[5 + i].tier)] * (1 + (a.seed * 7 + uint32_t(i) * 5) % 9); if (v > top) { top = v; a.item = 5 + i; } } }
	Fresh(s); s.news.push_back({"In the rock: " + Lower(Spell(s, a).name.c_str()), s.hours});
}
static void Caller(State& s) {  // nobody new from the table: a buyer, another pilot, or the count
	auto& a = s.caller; const int year = int(s.hours / YearHours); if (year > s.counted) { a = Extra(); a.sort = Sort_::Count_; a.state = 1; a.years = year; a.seed = uint32_t(year - 1); s.counted = year; double all = 0; for (double m : s.mined) all += m; a.n = std::max(0., all - s.landed); a.more = s.before; s.landed = all; s.before = a.n; }
	else { a = Extra(); a.seed = Next(s); a.state = 1; const bool mark = a.seed % 3 == 0; if (mark) { a.sort = Sort_::Mark; a.house = int(a.seed / 3 % 5); if (!CanFly(s, int(Rivals[a.house].rock))) a.house = 0; const double p = std::clamp((s.clean + 8.) / (s.cracks + 10.), .5, .985); a.n = std::clamp(std::floor(std::log(1 + (30 + 4. * std::min(20, s.marks)) * (1 - p)) / -std::log(p)), 4., 80.);  /* the row somebody with your share of clean cuts makes once in thirty cuts or so, and once in more after every mark you beat */ a.more = 8 + std::min(12, s.marks / 2 * 2); a.rock = int(Rivals[a.house].rock); }
		else { a.sort = Sort_::Order; int best = -1; double low = 1e18; for (int i = 0; i < NHouses; i++) { const auto& h = Houses[i]; if (int(h.wants) > int(Item::Silicate) && (!s.found[size_t(h.wants)] || s.phase < 1 || s.book.haul[size_t(h.wants)] * 8 < h.base)) continue; const double v = s.asked[size_t(i)] + (a.seed * 7 + uint32_t(i) * 3) % 5 * .1; if (v < low) { low = v; best = i; } } a.house = best; const int k = s.house[size_t(best)]; a.item = int(Houses[best].wants); a.n = Lot(s, best, std::max(0, k - 1)); a.more = std::max(Lot(s, best, k + (k == 0)), std::ceil(a.n * 2.4) / 2); a.years = s.favour[size_t(best)]; s.favour[size_t(best)] = false; s.asked[size_t(best)] = a.seed; }
	}
	Fresh(s); s.news.push_back({"At the airlock: " + Spell(s, a).text, s.hours});
}
static void Grow(State& s, int i, int by) { for (; by > 0; by--) { const int k = ++s.house[size_t(i)]; if (k == 3) s.news.push_back({Houses[i].third, s.hours}); if (k == 6) s.news.push_back({Houses[i].sixth, s.hours}); } Perks(s); }
static double Stow(State& s, Item i, double n) { const double k = i >= Item::Frame ? n : std::min(n, std::max(0., StoreCap(s) - Stored(s))); s.store[int(i)] += k; if (k < n) Earn(s, (n - k) * Items[int(i)].price * .8); return k; }  // what there is no room for is sold as it is
const char* CanAnswer(const State& s, bool door, int w) { const auto& a = door ? s.caller : s.found_; return w < 1 || w > 2 || a.sort == Sort_::None ? "No such thing" : a.state > 1 ? "Under way" : nullptr; }
bool Answer(State& s, bool door, int w) {
	if (CanAnswer(s, door, w)) return false; auto& a = door ? s.caller : s.found_; const Telling t = Spell(s, a);
	if (a.sort == Sort_::Order || a.sort == Sort_::Mark) { a.state = 1 + w; a.have = 0; a.due = s.hours + JobHours; Deliver(s); return true; }
	const Extra was = a; a = Extra(); if (was.sort == Sort_::Count_) s.bonus = int(Bonuses[w == 1 ? was.seed % NBonuses : (was.seed + 1 + was.seed / NBonuses % (NBonuses - 1)) % NBonuses].gain.perk);
	else if (w == 2) { Earn(s, Fee(s, was) * (was.sort == Sort_::People ? .5 : 1)); if (was.sort != Sort_::Log && was.sort != Sort_::Seam) s.favour[size_t(was.house)] = true; }
	else if (was.sort == Sort_::People) s.know[was.rock] += 12; else if (was.sort == Sort_::Log || was.sort == Sort_::Seam) s.tip = was; else Stow(s, Item(was.item), was.n);
	s.news.push_back({t.ways[w - 1].seen, s.hours}); if (was.sort != Sort_::Count_ && w == 2) Grow(s, was.house, was.sort == Sort_::People ? 2 : 1); Perks(s); return true;
}
static void Settled(State& s) {  // a job from the airlock is done
	const Extra a = s.caller; const Telling t = Spell(s, a); s.caller = Extra(); Fresh(s); s.news.push_back({t.ways[a.state - 2].seen, s.hours});
	if (a.sort == Sort_::Mark) { s.marks++; if (a.state == 2) Earn(s, Stake(s)); else s.know[a.rock] += 20; } else if (a.state == 3) Grow(s, a.house, 1); else if (!s.house[size_t(a.house)]) s.house[size_t(a.house)] = 1;
}
bool Working(const State& s, Job& j) {  // the one thing somebody is waiting for, from the table or not
	if (s.ask.row >= 0) { const auto& w = Life[s.ask.row].ways[s.life[size_t(s.ask.row)] - 2]; j = {Life[s.ask.row].name, w.name, w.task, w.what, s.ask.have, w.n, 0}; return true; }
	if (s.caller.state < 2) return false; const Telling t = Spell(s, s.caller); const auto& w = t.ways[s.caller.state - 2]; j = {t.name, w.name, w.task, w.what, s.caller.have, w.n, s.caller.due}; return true;
}
static void Charted(State& s) {  // the rock from a log takes the place of one nobody has sounded
	const Extra a = s.tip; if (a.sort != Sort_::Log && a.sort != Sort_::Seam) return; Site* at = nullptr; for (auto& t : s.sites) if (t.zone == a.zone && !t.heard && !t.saved && !t.outpost && !t.mark && t.named < 0 && t.sold < 0) at = &t; if (!at) for (auto& t : s.sites) if (t.zone == a.zone && !t.outpost && !t.mark && t.named < 0 && (!at || t.tonnes < at->tonnes)) at = &t; if (!at) return;
	Site t = NewSite(s, a.zone); t.rock = Rock(a.rock); t.grade = Grade::Rich; t.vein = Item(a.item); static const double size[] = {0, 8, 4, .5, .1}; t.left = size[int(Items[a.item].tier)]; t.tonnes = std::max(t.tonnes, 80.); t.heard = std::max(t.heard, 2); t.saved = true; *at = t; s.tip = Extra();
}
static bool Met(const State& s, LifeSort k) { for (int i = 0; i < NLife; i++) if (s.life[i] && Life[i].sort == k) return true; return false; }
static double Sooner(const State& s) { return std::clamp(Turned(s, LifeSort::Find) - 40, 0, 22); }  // hours off the quiet spell once most of the table is used: by then little else in the yard is new
static void Unearth(State& s, int zone, int rock) {  // something in the rock, when it has been quiet for a while
	if (!LifeOn || s.hours < FirstFind || Waiting(s, LifeSort::Find) >= 0 || s.found_.state) return; const bool first = !Turned(s, LifeSort::Find); if (!first && s.hours - s.calmAt < Calm - Sooner(s)) return;
	int at = -1; uint32_t low = ~0u; for (int i = 0; i < NLife; i++) if (Life[i].sort == LifeSort::Find && !s.life[i]) { const int far = Life[i].zone; const uint32_t h = Shuffle(s, i) >> 3 | uint32_t(far <= zone ? zone - far : far + 1) << 29; if (h < low || at < 0) { low = h; at = i; } }
	const int n = Turned(s, LifeSort::Find); if (at < 0 || (s.phase >= 2 && n >= 20 && s.strayed * 2 < n - 20)) { if (s.strayLast && s.ask.row < 0 && s.caller.state < 2 && s.hours - s.calmAt < Calm + 25) return; s.strayed++; s.strayLast = true; Stray(s, zone, rock); return; }  /* from the Shade on every third is made from parts, and when the table is empty all of them are. Two of those in a row only when nobody can call in between */ s.strayLast = false; s.life[at] = 1; Fresh(s); s.news.push_back({std::string("In the rock: ") + Life[at].name, s.hours});
}
const char* CanPick(const State& s, int i, int w) {
	if (i < 0 || i >= NLife || w < 1 || w > 2) return "No such thing"; const auto& d = Life[i]; if (s.life[i] >= 4) return "Settled"; if (s.life[i] >= 2) return "Under way"; if (d.sort != LifeSort::Build) return s.life[i] == 1 ? nullptr : "Not yet";
	if (!Opened(s, i)) return "Not yet"; if (s.crew.row >= 0) return "The crew is busy"; if (!s.book.home) return "Done at the dock"; if (s.cash < d.price) return "Not enough credits"; return s.store[d.ways[w - 1].what] + 1e-9 < d.ways[w - 1].n ? "Not enough ore" : nullptr;
}
bool Pick(State& s, int i, int w) {
	if (CanPick(s, i, w)) return false; const auto& d = Life[i]; const auto& a = d.ways[w - 1]; s.life[i] = uint8_t(1 + w); if (d.sort == LifeSort::Find) { if (w == 2) Earn(s, d.price); Turn(s, i); }
	else if (d.sort == LifeSort::Ask) { s.ask = {i, 0, 0}; Deliver(s); } else { s.cash -= d.price; s.store[a.what] -= a.n; s.supplied += a.n * Items[a.what].price; s.crew = {i, a.n, s.hours + d.hours * CrewPace[d.zone]}; } return true;
}
bool Asked(const State& s, double& have, double& want) { if (s.ask.row < 0) return false; have = s.ask.have; want = Life[s.ask.row].ways[s.life[size_t(s.ask.row)] - 2].n; return true; }
double Deliver(State& s) {
	Job w; if (!Working(s, w) || w.task != LifeTask::Bring) return 0; const double n = std::min(w.want - w.have, s.store[w.what]); if (n <= 0) return 0;
	if (s.ask.row < 0) { s.store[w.what] -= n; s.caller.have += n; s.supplied += n * Items[w.what].price; Earn(s, n * Items[w.what].price * (s.caller.state == 3 ? 1.4 : AskPay)); if (s.caller.have + 1e-6 >= w.want) Settled(s); return n; }
	s.store[w.what] -= n; s.ask.have += n; s.supplied += n * Items[w.what].price; Earn(s, n * Items[w.what].price * AskPay); if (s.ask.have + 1e-6 >= w.want) { const int i = s.ask.row; s.ask = LifeJob(); Turn(s, i); } return n;
}
void Dayturn(State& s) {
	if (!LifeOn) return; double a, b; if (s.crew.row >= 0 && s.hours >= s.crew.until) { const int i = s.crew.row; s.crew = LifeJob(); Turn(s, i); } if (Asked(s, a, b) && a + 1e-6 >= b) { const int i = s.ask.row; s.ask = LifeJob(); Turn(s, i); }
	if (s.hours >= FirstFind && s.clean && !Met(s, LifeSort::Find)) Unearth(s, 0, 0);  // the first evening does not hang on luck: what the last clean split missed turns up while the hold is emptied, and the first caller is at the airlock at the same docking
	if (Job j; s.caller.state > 1 && Working(s, j)) { if (j.have + 1e-6 >= j.want) Settled(s); else if (s.hours > s.caller.due) { s.news.push_back({s.caller.sort == Sort_::Mark ? "The bet has lapsed, and nobody lost by it." : Cap(Houses[s.caller.house].name) + " has bought elsewhere this time.", s.hours}); s.caller = Extra(); } }
	if (s.ask.row >= 0 || s.caller.state || Waiting(s, LifeSort::Ask) >= 0) return; bool first = true; int at = -1; for (int i = 0; i < NLife; i++) if (Life[i].sort == LifeSort::Ask) { first &= !s.life[i]; if (at < 0 && Opened(s, i)) at = i; }
	if (first ? s.hours < FirstFind : s.hours - s.calmAt < CalmAsk - Sooner(s)) return; const int n = Turned(s, LifeSort::Ask); if (!first && (at < 0 || int(s.hours / YearHours) > s.counted || (s.phase >= 2 && n >= 12 && s.called * 2 < n - 12))) { s.called++; s.strayLast = false; Caller(s); } else if (at >= 0) { s.strayLast = false;  s.life[at] = 1; Fresh(s); s.news.push_back({std::string("At the airlock: ") + Life[at].text, s.hours}); }
	int untried = 0; for (int i = 0; i < NNamed; i++) untried += !CanTry(s, i) && s.best[i] <= 0; if (at < 0 && untried < 2) Rumour(s);  // nobody left to call: they send word of rocks instead
}
// ---------------------------------------------------------------- deeds and benches
int Beaten(const State& s) { int n = 0; for (int i = 0; i < NNamed; i++) n += s.best[i] >= Named[i].target; return n; }
bool Counted(const State& s, int i, double& have, double& want) {  // how far along, for the ones that can be counted
	want = Deeds[i].want; have = 0; if (want <= 0) return false; auto sum = [](const auto& a) { double t = 0; for (auto x : a) t += x; return t; };
	switch (Deed(i)) {
	case Deed::Forty: case Deed::Hundred: case Deed::Thousand: case Deed::FiveThousand: have = s.clean; break; case Deed::TenRow: case Deed::QuarterRow: case Deed::HundredRow: have = s.deeds[i] ? want : std::max(s.streak, s.book.row >= want ? s.book.row : 0); break;
	case Deed::AllKinds: for (int n : s.book.clean) have += n > 0; break; case Deed::TenOrders: case Deed::HundredOrders: have = s.filled; break; case Deed::NoTow: have = s.book.dry; break; case Deed::FirstName: case Deed::SixNames: case Deed::TwelveNames: case Deed::AllNames: have = Beaten(s); break;
	case Deed::Held: have = s.stopped; break; case Deed::Drawer: have = sum(s.drawings); break; case Deed::OneOfEach: for (int k = int(Item::Sulfide); k < NRaw; k++) have += s.found[k]; break; case Deed::KnowOne: for (int k = 0; k < NRocks; k++) have = std::max(have, double(Rank(s, Rock(k)))); break; case Deed::KnowAll: have = 10; for (int k = 0; k < NRocks; k++) have = std::min(have, double(Rank(s, Rock(k)))); break;
	case Deed::FiveShips: for (int k = 0; k < 5; k++) have += Owns(s, k); break; case Deed::TwelveSails: case Deed::HalfSection: case Deed::Section: have = s.sails; break; case Deed::OneWork: for (auto& w : s.works) have = std::max(have, double(w.stage)); break; case Deed::AllWorks: for (auto& w : s.works) have += w.stage; break;
	case Deed::Slabs: have = s.slabs; break; case Deed::TenThousand: have = sum(s.mined); break; case Deed::Surveys: have = s.surveys; break; default: return false; }
	have = std::min(have, want); return true;
}
static bool Made(const State& s, int i) {  // read off the state. The three clean shifts cannot be: Dock writes those down
	double a, b; if (Counted(s, i, a, b)) return a >= b; switch (Deed(i)) { case Deed::FirstClean: return s.clean > 0; case Deed::Debt: return s.lien <= 0; case Deed::Slab: return s.slabs > 0; case Deed::OneChance: for (int k = 0; k < NNamed; k++) if (Named[k].twist == Twist::OneChance && s.best[k] >= Named[k].target) return true; return false; default: return false; }
}
void WriteUp(State& s) { for (int i = 0; i < NDeeds; i++) if (!s.deeds[i] && Made(s, i)) Note(s, Deed(i)); }
const char* CanMount(const State& s, int b, int w) {
	if (b < 0 || b >= NBenches || w < 1 || w > 2) return "No such fitting"; if (!Open_(s, b)) return Deeds[int(Benches[b].opens)].name; if (s.way[b] == w) return "Mounted"; if (!s.book.home) return "Done at the dock"; if (s.way[b] && s.cash < Benches[b].fee) return "Not enough credits"; return b == 1 && Load(s) > .001 ? "Empty the hold first" : nullptr;
}
bool Mount(State& s, int b, int w) { if (CanMount(s, b, w)) return false; if (s.way[b]) s.cash -= Benches[b].fee; s.way[b] = w; s.fuel = std::min(s.fuel, TankCap(s)); return true; }
// ---------------------------------------------------------------- save: named lines, so old saves survive new items
std::string Save(const State& s) {
	std::ostringstream o; o.precision(17); o << "overburden 1\n"; o << "n " << s.hours << ' ' << s.cash << ' ' << s.lien << ' ' << s.fuel << ' ' << s.hull << ' ' << s.toolHeat << ' ' << s.foam << ' ' << s.rng << ' ' << s.cracks << ' ' << s.clean << ' ' << s.bursts << ' ' << s.rescues << ' ' << s.filled << ' ' << s.streak << '\n'; o << "t " << int(s.threat) << ' ' << s.threatAt << ' ' << s.wake << ' ' << s.dust << ' ' << s.threatSide << ' ' << s.threatSize << ' ' << s.shut << ' ' << s.struck << ' ' << s.stopped << ' ' << s.stolen << ' ' << s.bright << '\n'; o << "h " << s.ship << ' ' << s.slabs << '\n'; o << "p " << s.phase << ' ' << s.fieldsMade << ' ' << s.given[0] << ' ' << s.given[1] << ' ' << s.given[2] << ' ' << s.given[3] << '\n'; if (s.queueOrder) o << "queue 1 " << s.queueJob << '\n';
	for (auto& t : s.sites) o << "s " << int(t.rock) << ' ' << t.zone << ' ' << int(t.grade) << ' ' << t.x << ' ' << t.y << ' ' << t.z << ' ' << t.radius << ' ' << t.tonnes << ' ' << int(t.vein) << ' ' << t.left << ' ' << t.heard << ' ' << t.saved << ' ' << t.mark << '\n'; for (auto& w : s.wrecks) o << "w " << w.zone << ' ' << w.x << ' ' << w.y << ' ' << w.z << ' ' << w.a << ' ' << w.b << ' ' << w.done << '\n';
	for (auto& p : s.outposts) { o << "o " << p.site << ' ' << p.shields << ' ' << p.stored << ' ' << p.health; for (double x : p.ore) o << ' ' << x; o << '\n'; } for (int i = 0; i < NRecipes; i++) if (s.drawings[i]) o << "r " << i << '\n'; for (int i = 0; i < NItems; i++) if (s.found[i]) o << "f " << i << '\n';
	for (int i = 0; i < NItems; i++) o << "i " << i << ' ' << s.store[i] << ' ' << s.hold[i] << ' ' << s.demand[i] << ' ' << s.keep[i] << ' ' << s.made[i] << ' ' << s.mined[i] << '\n';
	for (int i = 0; i < NUnlocks; i++) if (s.has[i]) o << "u " << i << '\n'; for (int i = 0; i < NRocks; i++) o << "k " << i << ' ' << s.know[i] << ' ' << s.luck[i] << '\n';
	for (auto& m : s.yard) o << "m " << int(m.type) << ' ' << m.x << ' ' << m.y << ' ' << m.turn << ' ' << m.recipe << ' ' << m.done << ' ' << m.has << ' ' << m.health << ' ' << m.clock << '\n'; for (auto& c : s.board) o << "c " << int(c.item) << ' ' << c.n << ' ' << c.reward << ' ' << c.due << '\n';
	o << "a " << s.sails << ' ' << s.supplied; for (double x : s.sailGiven) o << ' ' << x; o << '\n'; o << "d " << s.drones[0] << ' ' << s.drones[1] << ' ' << s.drones[2] << "\nq " << s.split << ' ' << s.shared << '\n';
	// late game: a line only when there is something to say, so an early save reads as it always did
	bool any = false; for (int i = 2; i < NShips; i++) any |= s.hulls[i];
	if (any) { o << "hulls"; for (bool h : s.hulls) o << ' ' << h; o << '\n'; }
	if (s.reserveShare) o << "shareOre 1\n";
 if (s.braceCell >= 0) o << "brace " << s.braceCell << '\n';
 if (s.sampleMark) o << "sample " << s.sampleMark << ' ' << s.sampleDelivered << '\n';
 if (s.backer || s.freeRepairs || s.lienPauseLeft || s.standing != std::array<int,3>{})
  o << "backer " << s.backer << ' ' << s.standing[0] << ' ' << s.standing[1] << ' ' << s.standing[2] << ' ' << s.lienPauseLeft << ' ' << s.freeRepairs << '\n';
 for (int i=0; i<4; ++i) if (s.bargains[i]) o << "bargain " << i << ' ' << s.bargains[i] << '\n';
 if (s.relayReply) o << "relayReply " << s.relayReply << ' ' << s.relayUntil << '\n';
 if (s.metered) o << "metered " << s.metered << '\n';
 for (int i = 0; i < InquiryCount; ++i) if (s.inquiry[i]) o << "inquiry " << i << ' ' << s.inquiry[i] << '\n';
	if (s.water) o << "water " << s.water << ' ' << s.waterAt << '\n';
	if (s.vapour > 0) o << "vapour " << s.vapour << '\n';
	if (s.surveys) o << "surveys " << s.surveys << ' ' << s.surveyDemand << ' ' << s.surveyPaid << '\n';
	if (s.line >= 0) o << "line " << s.line << ' ' << s.lineDone << ' ' << s.lineWait << ' ' << s.lineHas << '\n';
	for (int w = 0; w < NWorks; w++) { bool on = s.works[w].stage > 0; for (double g : s.works[w].given) on |= g > 0; if (on) { o << "works " << w << ' ' << s.works[w].stage; for (double g : s.works[w].given) o << ' ' << g; o << '\n'; } }
	for (int i = 0; i < MaxNamed; i++) if (s.heardOf[i] || s.best[i] > 0) o << "named " << i << ' ' << s.heardOf[i] << ' ' << s.best[i] << '\n';
	for (int i = 0; i < int(s.sites.size()); i++) { if (s.sites[i].sold >= 0) o << "sold " << i << ' ' << s.sites[i].sold << '\n'; if (s.sites[i].named >= 0) o << "place " << i << ' ' << s.sites[i].named << '\n'; }
	if (const auto& a = s.attempt; a.named >= 0) o << "try " << a.named << ' ' << a.again << ' ' << a.over << ' ' << a.tonnes << ' ' << a.vein << ' ' << a.clean << ' ' << a.kept << ' ' << a.clock << ' ' << a.run << '\n';
	if (const auto& b = s.book; b.trips || !b.home) { o << "book " << b.trips << ' ' << b.dry << ' ' << b.row << ' ' << b.load << ' ' << b.usual << ' ' << b.from << ' ' << b.home; for (double x : b.haul) o << ' ' << x; for (double x : b.learn) o << ' ' << x; for (int x : b.clean) o << ' ' << x; for (int x : b.rank) o << ' ' << x; o << '\n'; }
	for (int i = 0; i < NDeeds; i++) if (s.deeds[i] && s.deedAt[i] >= 0) o << "deed " << i << ' ' << s.deedAt[i] << '\n';
	any = false; for (int w : s.way) any |= w > 0; if (any) { o << "ways"; for (int w : s.way) o << ' ' << w; o << '\n'; }
	any = false; for (auto x : s.life) any |= x > 0; if (any) { o << "life " << s.calmAt << ' ' << s.ask.row << ' ' << s.ask.have << ' ' << s.crew.row << ' ' << s.crew.until << ' '; int n = MaxLife; while (!s.life[size_t(n - 1)]) n--; for (int i = 0; i < n; i++) o << char('0' + s.life[i]); o << '\n'; }
	const auto put = [&](const char* k, const Extra& a) { if (a.sort != Sort_::None) o << k << ' ' << int(a.sort) << ' ' << a.state << ' ' << a.seed << ' ' << a.house << ' ' << a.zone << ' ' << a.rock << ' ' << a.item << ' ' << a.years << ' ' << a.n << ' ' << a.more << ' ' << a.have << ' ' << a.due << '\n'; };
	put("stray", s.found_); put("caller", s.caller); put("tip", s.tip); if (s.strays || s.called) o << "loose " << s.strays << ' ' << s.strayed << ' ' << s.called << ' ' << s.marks << ' ' << s.counted << ' ' << s.bonus << ' ' << s.strayLast << ' ' << s.landed << ' ' << s.before << '\n'; for (int i = 0; i < NHouses; i++) if (s.house[size_t(i)] || s.asked[size_t(i)] || s.favour[size_t(i)]) o << "house " << i << ' ' << s.house[size_t(i)] << ' ' << s.asked[size_t(i)] << ' ' << s.favour[size_t(i)] << '\n';
	o << "end\n"; return o.str();
}
bool LoadState(State& out, const std::string& t) {
	std::istringstream in(t); std::string line, k; std::getline(in, line); if (line != "overburden 1") return false; State s; s.yard.clear(); s.board.clear(); s.sites.clear(); s.wrecks.clear(); bool end = false, book = false, calm = false, loose = false;
	while (std::getline(in, line)) {
		if (line.find_first_not_of(" \r\t") == std::string::npos) continue; std::istringstream l(line); l >> k; int a = 0; auto ok = [&](int n) { return a >= 0 && a < n; };
		if (k == "n") l >> s.hours >> s.cash >> s.lien >> s.fuel >> s.hull >> s.toolHeat >> s.foam >> s.rng >> s.cracks >> s.clean >> s.bursts >> s.rescues >> s.filled >> s.streak;
		else if (k == "h") { l >> a; if (!ok(NShips)) return false; s.ship = a; l >> s.slabs; if (!l) { s.slabs = 0; l.clear(); } }
		else if (k == "i") { l >> a; if (!ok(NItems)) return false; l >> s.store[a] >> s.hold[a] >> s.demand[a] >> s.keep[a] >> s.made[a] >> s.mined[a]; }
		else if (k == "t") { l >> a; if (!ok(5)) return false; s.threat = Threat(a); l >> s.threatAt >> s.wake >> s.dust >> s.threatSide >> s.threatSize >> s.shut >> s.struck >> s.stopped >> s.stolen >> s.bright; }
		else if (k == "a") { l >> s.sails >> s.supplied; for (double& x : s.sailGiven) l >> x; if (s.sails < 0 || s.sails > NSails) return false; }
		else if (k == "queue") { l >> s.queueOrder; if (int job; s.queueOrder && l >> job && !Workshop(job).plans.empty()) s.queueJob = job; }
  else if (k == "p") { l >> s.phase >> s.fieldsMade >> s.given[0] >> s.given[1] >> s.given[2] >> s.given[3]; if (s.phase < 0 || s.phase > NPhases) return false; }
		else if (k == "s") { Site q{}; int gr = 0, v = 0; l >> a >> q.zone >> gr >> q.x >> q.y >> q.z >> q.radius >> q.tonnes >> v >> q.left >> q.heard >> q.saved; if (!(l >> q.mark)) { q.mark = 0; l.clear(); } if (!ok(NRocks) || q.zone < 0 || q.zone >= NZones || gr < 0 || gr > 2 || v < 0 || v >= NRaw) return false; q.rock = Rock(a); q.grade = Grade(gr); q.vein = Item(v); s.sites.push_back(q); }
		else if (k == "w") { Wreck w{}; l >> w.zone >> w.x >> w.y >> w.z >> w.a >> w.b >> w.done; if (w.a < FirstAlt || w.b < FirstAlt || w.a >= NRecipes || w.b >= NRecipes) return false; s.wrecks.push_back(w); }
		else if (k == "o") { Outpost p{}; l >> p.site >> p.shields >> p.stored >> p.health; for (double& x : p.ore) l >> x; if (p.site < 0 || p.site >= int(s.sites.size())) return false; s.sites[p.site].outpost = true; s.outposts.push_back(p); }
		else if (k == "r") { l >> a; if (!ok(NRecipes)) return false; s.drawings[a] = true; } else if (k == "f") { l >> a; if (!ok(NItems)) return false; s.found[a] = true; }
		else if (k == "u") { l >> a; if (!ok(NUnlocks)) return false; s.has[a] = true; } else if (k == "k") { l >> a; if (!ok(NRocks)) return false; l >> s.know[a] >> s.luck[a]; }
		else if (k == "m") { l >> a; if (!ok(NMachines)) return false; Machine m{M(a), 0, 0, 0}; l >> m.x >> m.y >> m.turn >> m.recipe >> m.done >> m.has >> m.health >> m.clock; if (m.recipe >= int(Recipes.size()) || m.recipe < -1) return false; s.yard.push_back(m); }
		else if (k == "c") { l >> a; if (!ok(NItems)) return false; Contract c{Item(a), 0, 0, 0, -1}; l >> c.n >> c.reward >> c.due; s.board.push_back(c); } else if (k == "d") l >> s.drones[0] >> s.drones[1] >> s.drones[2]; else if (k == "q") l >> s.split >> s.shared;
		else if (k == "hulls") { for (auto& h : s.hulls) l >> h; }
		else if (k == "shareOre") l >> s.reserveShare;
  else if (k == "brace") {
   if (!(l >> s.braceCell) || s.braceCell < 0 || s.braceCell >= YardW*YardH) return false;
  } else if (k == "sample") {
   if (s.sampleMark || !(l >> s.sampleMark >> s.sampleDelivered) ||
       (s.sampleMark != 11 && s.sampleMark != 14)) return false;
  } else if (k == "backer") {
   if (!(l >> s.backer >> s.standing[0] >> s.standing[1] >> s.standing[2] >> s.lienPauseLeft >> s.freeRepairs)
       || s.backer < 0 || s.backer > 3 || s.freeRepairs < 0 || s.freeRepairs > 3 || s.lienPauseLeft < 0 || s.lienPauseLeft > 40000) return false;
   for (int n : s.standing) if (n < -3 || n > 3) return false;
  } else if (k == "bargain") {
   int way;
   if (!(l >> a >> way) || !ok(4) || s.bargains[a] || way < 1 || way > (a == 3 ? 3 : 2)) return false;
   s.bargains[a] = way;
  } else if (k == "relayReply") {
   if (!(l >> s.relayReply >> s.relayUntil) || s.relayReply < 1 || s.relayReply > 2 || s.relayUntil < 0) return false;
  } else if (k == "metered") {
   if (!(l >> s.metered) || s.metered < 0) return false;
  } else if (k == "inquiry") {
   int way;
   if (!(l >> a >> way) || !ok(InquiryCount) || way < 1 || way > 2 || s.inquiry[a]) return false;
   s.inquiry[a] = way;
  }
		else if (k == "water") { l >> a; if (!ok(4)) return false; s.water = a; l >> s.waterAt; }
		else if (k == "vapour") l >> s.vapour;
		else if (k == "surveys") l >> s.surveys >> s.surveyDemand >> s.surveyPaid;
		else if (k == "line") { l >> a; if (!ok(NRecipes)) return false; s.line = a; l >> s.lineDone >> s.lineWait >> s.lineHas; }
		else if (k == "works") { l >> a; if (!ok(NWorks)) return false; l >> s.works[a].stage; for (double& g : s.works[a].given) l >> g; if (s.works[a].stage < 0 || s.works[a].stage > NStages) return false; }
		else if (k == "named") { l >> a; if (!ok(MaxNamed)) return false; l >> s.heardOf[a] >> s.best[a]; }
		else if (k == "sold") { l >> a; if (!ok(int(s.sites.size()))) return false; l >> s.sites[a].sold; }
		else if (k == "place") { l >> a; if (!ok(int(s.sites.size()))) return false; l >> s.sites[a].named; if (s.sites[a].named < 0 || s.sites[a].named >= NNamed) return false; }
		else if (k == "try") { auto& q = s.attempt; l >> a >> q.again >> q.over >> q.tonnes >> q.vein >> q.clean >> q.kept >> q.clock >> q.run; if (a >= 0 && a < NNamed) q.named = a; else q = Attempt{}; } else if (k == "end") end = true;
		else if (k == "book") { auto& b = s.book; l >> b.trips >> b.dry >> b.row >> b.load >> b.usual >> b.from >> b.home; for (double& x : b.haul) l >> x; for (double& x : b.learn) l >> x; for (int& x : b.clean) l >> x; for (int& x : b.rank) l >> x; book = true; }
		else if (k == "life") { std::string met; l >> s.calmAt >> s.ask.row >> s.ask.have >> s.crew.row >> s.crew.until >> met; if (l.fail() || int(met.size()) > NLife) return false; for (size_t i = 0; i < met.size(); i++) { if (met[i] < '0' || met[i] > '5') return false; s.life[i] = uint8_t(met[i] - '0'); }
			auto fits = [&](const LifeJob& j, LifeSort q) { return j.row == -1 || (j.row >= 0 && j.row < NLife && Life[j.row].sort == q && (s.life[size_t(j.row)] == 2 || s.life[size_t(j.row)] == 3)); }; if (!fits(s.ask, LifeSort::Ask) || !fits(s.crew, LifeSort::Build)) return false; if (s.crew.row >= 0) s.crew.have = Life[s.crew.row].ways[s.life[size_t(s.crew.row)] - 2].n; calm = true; }
		else if (k == "deed") { l >> a; if (!ok(NDeeds)) return false; s.deeds[a] = true; l >> s.deedAt[a]; }
		else if (k == "stray" || k == "caller" || k == "tip") { Extra q; l >> a >> q.state >> q.seed >> q.house >> q.zone >> q.rock >> q.item >> q.years >> q.n >> q.more >> q.have >> q.due; const bool door = a == int(Sort_::Order) || a == int(Sort_::Mark) || a == int(Sort_::Count_); if (l.fail() || a < 1 || a >= int(Sort_::End) || door != (k == "caller") || (k == "tip" && a != int(Sort_::Log) && a != int(Sort_::Seam)) || q.state < 1 || q.state > (a == int(Sort_::Order) || a == int(Sort_::Mark) ? 3 : 1) || q.house < 0 || q.house >= (a == int(Sort_::Mark) ? int(sizeof(Rivals) / sizeof(Rivals[0])) : NHouses) || q.zone < 0 || q.zone >= NZones || q.rock < 0 || q.rock >= NRocks || q.item < 0 || q.item >= NItems) return false; q.sort = Sort_(a); (door ? s.caller : k == "tip" ? s.tip : s.found_) = q; }
		else if (k == "loose") { l >> s.strays >> s.strayed >> s.called >> s.marks >> s.counted >> s.bonus >> s.strayLast >> s.landed >> s.before; if (s.bonus < 0 || s.bonus >= int(Perk::Count)) return false; loose = true; }
		else if (k == "house") { l >> a; if (!ok(NHouses)) return false; l >> s.house[size_t(a)] >> s.asked[size_t(a)] >> s.favour[size_t(a)]; if (s.house[size_t(a)] < 0) return false; }
		else if (k == "ways") { for (int& w : s.way) { l >> w; if (w < 0 || w > 2) return false; } }
		if (l.fail()) return false;
	}
	if (!end) return false; if (!loose) s.counted = int(s.hours / YearHours);  /* years that nobody counted stay uncounted */ Perks(s); if (!calm) s.calmAt = s.hours; if (!book) { s.book.row = s.streak; for (int i = 0; i < NRocks; i++) s.book.rank[i] = Rank(s, Rock(i)); } Fleet(s); for (int i = 0; i < NDeeds; i++) if (!s.deeds[i] && Made(s, i)) s.deeds[i] = true;  /* made before anybody wrote them down: true, and no news */ if (!Owns(s, s.ship)) s.ship = 0; Marks(s); out = s; return true;
}
}  // namespace ob
