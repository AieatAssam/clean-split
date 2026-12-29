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

static bool closeTo(double a, double b) { return std::abs(a-b) < 1e-8; }

// A straight feed belt with unobstructed bays below it.
static State deck() {
    State s;
    s.yard = {{M::Hopper,0,2,0}, {M::Reactor,20,10,0}};
    for (int x=2; x<20; ++x) s.yard.push_back({M::Conveyor,x,3,0});
    return s;
}

static Machine batch(M type, int x) {
    Machine m{type,x,4,0};
    for (int i=0; i<FirstAlt; ++i) if (Recipes[i].at == type) {
        m.recipe = i;
        m.has = true;
        break;
    }
    return m;
}

static void water() {
    for (M type : {M::Electrolyser,M::PolymerReactor}) {
        State s = deck();
        s.yard.push_back(batch(M::Retort,2));
        s.yard.push_back(batch(M::Retort,6));
        Tick(s,.01);
        const auto before = Save(s);
        const auto v = PreviewPlace(s,type,4,4,0);
        assert(Save(s) == before && v.joins && v.waterLink && v.partners.size()==2);
        assert(closeTo(v.powerDelta,Machines[int(type)].power*.88));
        assert(v.heatDelta==Machines[int(type)].heat);
        const double used = s.use;
        s.yard.push_back(batch(type,4));
        Tick(s,.01);
        assert(s.yard.back().waterLink && closeTo(s.use-used,-v.powerDelta));
        s.yard[20].health = s.yard[21].health = .2;
        Tick(s,.01);
        assert(!s.yard.back().waterLink && closeTo(s.use,2-Machines[int(type)].power));
        assert(!PreviewPlace(s,type,8,10,0).joins);
    }
}

static void slag() {
    int tested = 0;
    for (int i=0; i<NRecipes; ++i) if (Recipes[i].at == M::SinterPress) {
        ++tested;
        State s = deck();
        s.yard.push_back(batch(M::Smelter,2));
        s.yard.push_back(batch(M::GlassFurnace,7));
        Tick(s,.01);
        auto v = PreviewPlace(s,M::SinterPress,5,4,0);
        assert(v.heatLink && v.slagLink && closeTo(v.heatDelta,25-.15*(60+40)));
        s.yard.back().clock = 1.5;
        assert(closeTo(PreviewPlace(s,M::SinterPress,5,4,0).heatDelta,25-.15*(60+40*std::pow(1.5,1.32))));
        s.yard.back().clock = 1;
        const auto& r = Recipes[i];
        s.yard.push_back({M::SinterPress,5,4,0,i});
        for (auto q : r.in) if (q.n>0) s.store[int(q.item)]=q.n;
        Tick(s,.01);
        assert(s.yard.back().slagLink && closeTo(s.store[0],0));
        State cancelled = s;
        Remove(cancelled,int(cancelled.yard.size())-1);
        assert(closeTo(cancelled.store[0],r.in[0].n));
        s.yard.back().done = .99999;
        Tick(s,.01);
        assert(closeTo(s.store[0],.15*r.in[0].n));
        assert(closeTo(s.store[int(Item::Water)],0));
        assert(s.store[int(Item::Block)] == r.n);
        Tick(s,.01);
        assert(!s.yard.back().slagLink);
    }
    assert(tested >= 2);
}

static void dust() {
    for (M t : {M::Separator,M::Assembly}) for (M source : {M::AutoCutter,M::SinterPress}) {
        State s = deck();
        s.yard.push_back(batch(source,2));
        Tick(s,.01);
        assert(PreviewPlace(s,t,4,4,0).dustPenalty);
        s.yard.push_back(batch(t,4));
        Tick(s,.01);
        const double slow = s.yard[21].rate;
        assert(s.yard[21].dustPenalty && slow > 0);
        s.yard.push_back({M::Fence,13,4,0});
        Tick(s,.01);
        assert(s.yard[21].dustPenalty);
        s.yard.back().x = 12;
        Tick(s,.01);
        assert(!s.yard[21].dustPenalty && closeTo(slow,.90*s.yard[21].rate));
        s.yard.back().health = .34;
        Tick(s,.01);
        assert(s.yard[21].dustPenalty);
        s.yard[20].health = 0;
        Tick(s,.01);
        assert(!s.yard[21].dustPenalty);
    }
}

static void bus() {
    State starter;
    starter.store[int(Item::Ice)] = 4;
    Tick(starter,.01);
    assert(starter.yard[3].rate == 1);
    for (auto& m : starter.yard) assert(m.busScale==1 && !m.dustPenalty);
    State s = deck();
    const double scales[] = {1,1,.85,.72,.60,.60};
    for (int i=0;i<6;++i) {
        const int x=2+2*i;
        assert(PreviewPlace(s,M::Electrolyser,x,4,0).busScale==scales[i]);
        s.yard.push_back(batch(M::Electrolyser,x));
        Tick(s,.001);
        assert(s.yard.back().busScale==scales[i]);
        assert(closeTo(s.yard.back().rate,.2*scales[i]));
    }
    s.yard[20].health=0;
    s.yard[21].has=false;
    Tick(s,.01);
    assert(s.yard[22].busScale==1 && s.yard[24].busScale==.85);
    s.has[int(U::SecondYard)] = s.has[int(U::Electrolysis)] = true;
    assert(SetLine(s,s.yard.back().recipe));
    s.store[int(Item::Water)] = 12;
    Tick(s,.1);
    assert(closeTo(s.lineDone,.1*4/Recipes[s.line].hours));
    State restored;
    assert(LoadState(restored,Save(s)));
    assert(restored.yard.back().busScale==1);
    Tick(restored,.001);
    assert(restored.yard.back().busScale==.60);
}

int main() { water(); slag(); dust(); bus(); yard(); foam(); supplies(); }
