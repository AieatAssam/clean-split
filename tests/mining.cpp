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

int main() {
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
    for (int fps : {24, 60, 120}) for (int job : {0, 8}) {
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
        assert(count && (job ? slow < count / 2 : slow > count / 2));
    }
}
