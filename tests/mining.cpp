#include "../Game/Source/Overburden/Rules/Rules.h"
#include <cassert>
#include <cmath>
#include <cstdio>
using namespace ob;

static State transport(int frames, double heat, bool quilt) {
    State s{};
    if (quilt) {
        State saved{};
        for (int i = 0; i < NLife; ++i)
            if (std::string(Life[i].name) == "Lagging") saved.life[i] = 4;
        assert(LoadState(s, Save(saved)));
        assert(Has_(s, Perk::Insulation) == .5);
    }
    for (auto& m : s.yard) m.recipe = -1; // no retort consuming stock
    s.hold[int(Item::Ice)] = s.hold[int(Item::Ammonia)] = 1;
    s.hold[int(Item::IronOre)] = 1;
    s.store[int(Item::Ice)] = 2;
    Tick(s, 1);
    assert(Load(s) == 3);
    Burn(s, 1);

    s.toolHeat = heat;
    for (int i = 0; i < frames; ++i) Tick(s, 1. / frames);
    assert(s.store[int(Item::Ice)] == 2 && s.hold[int(Item::IronOre)] == 1);
    assert(s.hold[int(Item::Ammonia)] < s.hold[int(Item::Ice)]);
    assert(std::abs(Load(s) + s.out.vented - 3) < 1e-10);
    Dock(s);
    assert(std::abs(s.slip.tonnes + s.slip.vented - 3) < 1e-10);
    return s;
}

static void primers() {
    State s{};
    Site t{};
    t.rock = Rock::Monolith;
    t.vein = Item::Chromite;
    s.store[int(Item::Coolant)] = 5;
    s.store[int(Item::Relief)] = 2;
    s.store[int(Item::Round)] = 5;
    Crack c = Begin(s,t);
    c.strain = .45;
    s.toolHeat = .95;
    assert(ApplySupply(s,Item::Coolant,&c,&t));
    assert(s.toolHeat == 0 && c.prime == Prime::None);
    c.strain = .44;
    assert(ApplySupply(s,Item::Coolant,&c,&t) && c.prime == Prime::None);
    c.strain = .45;
    auto plain = c;
    State control = s;
    assert(ApplySupply(s,Item::Coolant,&c,&t) && c.prime == Prime::Cryo);
    Heat(s,c,.01);
    Heat(control,plain,.01);
    assert(std::abs((c.strain-.45)*.65 - (plain.strain-.45)) < 1e-9);
    assert(ApplySupply(s,Item::Relief,&c,&t));
    assert(!ApplySupply(s,Item::Relief,&c,&t));
    c.strain = (c.lo+c.hi)/2;
    assert(Let(s,c) == Release::Clean && c.bonus == CutBonus::Spall && c.prime == Prime::None);
    t.left = 1;
    auto piece = Assay(s,t,2,Release::Clean,nullptr,c.bonus);
    assert(std::abs(piece[int(t.vein)]-.54)<1e-9 && std::abs(t.left-.46)<1e-9);
    t.left = 3;
    piece = Assay(s,t,1,Release::Clean,nullptr,c.bonus);
    assert(std::abs(piece[int(t.vein)]-.6)<1e-9 && std::abs(t.left-2.4)<1e-9);
    t.left = .01;
    piece = Assay(s,t,2,Release::Clean,nullptr,c.bonus);
    assert(t.left == 0 && piece[int(t.vein)] == .01);
    t.left = 1; t.named = 0; s.attempt.again = true;
    assert(Assay(s,t,2,Release::Clean,nullptr,c.bonus)[int(t.vein)] == 0);
    t.named = -1;
    s.ship = int(Hull_::Heron);
    c = Begin(s,t);
    c.strain = c.strain2 = (c.lo+c.hi)/2;
    assert(ApplySupply(s,Item::Coolant,&c,&t));
    assert(Let(s,c) == Release::Clean && c.slab && c.bonus == CutBonus::Spall);
    s.ship = int(Hull_::Auk);
    c = Begin(s,t);
    assert(ApplySupply(s,Item::Round,&c,&t) && c.prime == Prime::None);
    assert(ApplySupply(s,Item::Round,&c,&t) && c.prime == Prime::Resonant);
    c.strain = (c.lo+c.hi)/2;
    c.wedge.fill(c.strain);
    const double heat = s.toolHeat;
    assert(Let(s,c) == Release::Clean && c.bonus == CutBonus::ExtraPiece);
    assert(c.prime == Prime::None && s.toolHeat == heat);
    assert(CutTonnes(2,BlockSize,100,c.bonus) == 2*(BlockSize+1));
    assert(CutTonnes(2,BlockSize,.3,c.bonus) == .3);
    s.ship = 0;
    s.has[int(U::PairedBeam)] = true;
    c = Begin(s,t);
    assert(ApplySupply(s,Item::Round,&c,&t));
    c.strain = c.lo;
    assert(Let(s,c) == Release::Clean && c.bonus == CutBonus::ExtraPiece);
    for (auto item : {Item::Round, Item::Coolant}) {
        c.strain = 1;
        assert(ApplySupply(s,item,&c,&t));
        assert(Let(s,c) == Release::Burst && c.prime == Prime::None && c.bonus == CutBonus::None);
    }
}

int main() {
    for (Rock rock : {Rock::Metal, Rock::Monolith}) {
        State s;
        Site t{};
        t.rock = rock;
        auto seam = BeginCut(s,t,8);
        auto plain = seam;
        plain.surge = 0;
        State ref = s;
        Heat(s,seam,.01);
        Heat(ref,plain,.01);
        assert(seam.strain > plain.strain * 1.5);
        const double start = seam.lo - .18;
        seam.strain = plain.strain = start;
        Heat(s,seam,.005);
        Heat(ref,plain,.005);
        assert(std::abs(seam.strain - plain.strain) < 1e-8);
    }
    primers();
    for (Item vein : {Item::RareEarth, Item::Presolar, Item::Lonsdaleite}) {
        State s{};
        Site seam{};
        seam.vein = vein;
        seam.left = 1;
        Site intact = seam;
        const auto good = Assay(s, intact, 1, Release::Clean);
        const auto bad = Assay(s, seam, 1, Release::Burst);
        assert(good[int(vein)] > 0);
        assert(bad[int(vein)] == (vein == Item::RareEarth ? .5 * good[int(vein)] : 0));
    }
    const double loss = transport(1, 0, false).slip.vented;
    assert(std::abs(loss - transport(3600, 0, false).slip.vented) < 1e-10);
    assert(transport(1, 1, false).slip.vented > loss);
    assert(transport(1, 0, true).slip.vented < loss);
    for (int fps : {24, 30, 60, 120}) for (int job : {0, 8}) {
        int count = 0, slow = 0;
        double duration = 0;
        for (int r = 0; r < NRocks; ++r) for (int seed = 1; seed <= 50; ++seed) {
            State s{};
            s.rng = seed * 131071;
            Site t{};
            t.rock = Rock(r);
            Crack c = BeginCut(s, t, job);
            if (c.surge == 0) continue;
            Sound(s, c, &t, 3);
            double a, b;
            Window(c, a, b);
            assert(a == c.lo && b == c.hi);
            Crack widened = c;
            widened.relief = true;
            double low, high;
            Window(widened, low, high);
            assert(low < a && high > b);
            widened.strain = b + .03;
            assert(Let(s, widened) == Release::Clean);
            Crack early = c;
            early.strain = a - .01;
            assert(Let(s, early) == Release::Slip);
            int frames = 0;
            while (c.strain < a) {
                Heat(s, c, 1. / fps);
                if (++frames > fps * 60) return 1;
            }
            Crack first = c;
            assert(Let(s, first) == Release::Clean);
            int green = 0;
            while (c.strain <= b) {
                Heat(s, c, 1. / fps);
                if (++green > fps * 2) return 1;
            }
            assert(Let(s, c) == Release::Burst);
            assert(green >= 3);
            slow += green > .25 * fps;
            duration += double(green) / fps;
            ++count;
        }
        std::printf("%d fps job %d: %.3f s, 250ms reaction %d/%d\n", fps, job, duration / count, slow, count);
        assert(count && (job ? slow < count / 10 : slow > count / 2));
        if (job) assert(duration / count >= .14 && duration / count <= .19);
    }
}
