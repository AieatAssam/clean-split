#include "../Game/Source/Overburden/Rules/Rules.h"
#include <cassert>
#include <cmath>
using namespace ob;

static void yard() {
    State s{};
    s.yard = {{M::Hopper,3,2,0}, {M::Retort,3,4,0}, {M::GlassFurnace,5,4,0},
              {M::Conveyor,5,3,0}, {M::Solar,0,0,0}, {M::Solar,4,0,0},
              {M::Radiator,3,6,0}};
    for (int i : {1,2}) for (int j = 0; j < FirstAlt; ++j)
        if (Recipes[j].at == s.yard[i].type && s.yard[i].recipe < 0) s.yard[i].recipe = j;
    s.store[int(Item::Ice)] = s.store[int(Item::Silicate)] = 10;
    Tick(s, .01);
    assert(s.yard[1].heatLink && s.yard[2].heatLink);
    // One radiator splits 45 kW over 15 + 40 * .85 kW of load.
    assert(std::abs(s.yard[2].rate - 45./49) < 1e-8);
    assert(std::abs(s.yard[1].rate - 1.2 * 45./49) < 1e-8);
    s.yard.push_back({M::Radiator,4,6,0});
    Tick(s, .01);
    assert(s.yard[1].rate == 1.2);
    s.yard[2].health = 0;
    Tick(s, .01);
    assert(!s.yard[1].heatLink && s.yard[1].rate == 1);
    s.yard[2].health = 1;
    s.yard[2].has = false;
    s.store[int(Item::Silicate)] = 0;
    Tick(s, .01);
    assert(!s.yard[1].heatLink && !s.yard[2].heatLink);
    s.yard.push_back({M::Reactor,0,6,0}); // corner only
    Tick(s, .01);
    assert(!s.yard[1].heatLink);
    s.yard.back().y = 4;
    s.store[int(Item::Silicate)] = 10;
    Tick(s, .01);
    assert(s.yard[1].heatLink && s.yard.back().heatLink && s.yard[2].heatLink);
    assert(std::abs(s.yard[1].rate / s.yard[2].rate - 1.2) < 1e-8);
}

static void foam() {
    State s{};
    s.ship = int(Hull_::Pelican);
    Site t{};
    t.rock = Rock::Icy;
    t.tonnes = 10;
    Crack c = Begin(s, t);
    c.strain = .5;
    double jet = Vent(s, t.rock), normal = Bag(s, c, t, .1);
    assert(jet > 0 && normal > 0);
    s.foam = 60;
    assert(std::abs(Vent(s, t.rock) - .15 * jet) < 1e-9);
    assert(std::abs(Bag(s, c, t, .1) - 1.5 * normal) < 1e-9);
    assert(std::abs(c.bag + t.tonnes - 10) < 1e-9);
    s.vapour = BagCap - c.bag;
    assert(Bag(s, c, t, 1) < 1e-9);
    Cool(s, 60, false);
    assert(Vent(s, t.rock) == jet);
}

static void supplies() {
    State s{};
    assert(NextSupply(s, -1) == -1);
    int slot = -1;
    for (auto i : Supplies) s.store[int(i)] = 1;
    for (int i = 0; i < 6; ++i) {
        slot = NextSupply(s, slot);
        assert(slot == i);
    }
    assert(NextSupply(s, slot) == 0);
    for (auto i : Supplies) if (i != Item::Foam && i != Item::Kick) s.store[int(i)] = 0;
    assert(NextSupply(s, -1) == 2 && NextSupply(s, 2) == 4 && NextSupply(s, 4) == 2);
    assert(ApplySupply(s, Item::Foam, nullptr, nullptr) && s.foam == 60);
    assert(NextSupply(s, 2) == 2);
    assert(ApplySupply(s, Item::Kick, nullptr, nullptr));
    assert(!ApplySupply(s, Item::Kick, nullptr, nullptr));
    assert(NextSupply(s, -1) == -1);

    auto& site = s.sites.front();
    site.heard = 2;
    auto c = Begin(s, site);
    s.store[int(Item::Round)] = 2;
    assert(!ApplySupply(s, Item::Round, nullptr, nullptr));
    assert(ApplySupply(s, Item::Round, &c, &site));
    assert(c.prime == Prime::Resonant && site.heard == 4 && s.store[int(Item::Round)] == 1);
    State loaded{};
    const auto save = Save(s);
    assert(save.find("\nprime ") == std::string::npos && LoadState(loaded, save));
    assert(loaded.store[int(Item::Round)] == 1 && loaded.foam == 60);
    assert(Begin(loaded, loaded.sites.front()).prime == Prime::None);
    bool checked = false;
    for (int i = 0; i < NNamed; ++i) if (Named[i].twist == Twist::Deaf) {
        site.named = i;
        auto deaf = Begin(s, site);
        const double err = deaf.err;
        assert(!ApplySupply(s, Item::Round, &deaf, &site));
        assert(deaf.err == err && deaf.prime == Prime::None && site.heard == 4);
        assert(s.store[int(Item::Round)] == 1);
        checked = true;
    }
    assert(checked);
}

int main() { yard(); foam(); supplies(); }
