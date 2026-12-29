// Single-axis step response of the same rate controller used by AOrePawn.
#include "../Game/Source/Overburden/Rules/Steering.h"
#include <cassert>
#include <cstdio>

using namespace ob;
static double turn(const Steering& control, int hz, double target) {
    double angle = 0, rate = 0, halfway = 0;
    const int count = int(std::ceil(120. / hz));
    const double dt = 1. / (count * hz);
    for (int frame = 0; frame < hz * 3; ++frame) {
        for (int i = 0; i < count; ++i) {
            const double error = target - angle;
            const double wanted = std::copysign(control.TargetRate(std::abs(error)), error);
            const double dv = std::clamp(wanted - rate, -control.torque * dt, control.torque * dt);
            angle += (rate + dv / 2) * dt;
            rate += dv;
            assert(std::abs(rate) <= control.rate + .001);
            assert(angle <= target + .01);
        }
        if (frame + 1 == hz / 2) halfway = angle;
    }
    assert(std::abs(target - angle) < .01 && std::abs(rate) < .01);
    return halfway;
}
int main() {
    for (int ship = 0; ship < 5; ++ship) {
        State s;
        s.ship = ship;
        s.fuel = TankCap(s);
        const Steering empty(s);
        s.hold[0] = HoldCap(s);
        const Steering full(s);
        const double a = turn(empty, 60, 30), b = turn(full, 60, 30);
        assert(b < a * .85);
        assert(full.rate < empty.rate && full.torque < empty.torque);
        for (int hz : {24, 30, 60, 90, 120, 144}) {
            assert(std::abs(turn(empty, hz, 30) - a) < .1);
            assert(std::abs(turn(full, hz, 30) - b) < .1);
            turn(full, hz, .25);
        }
        printf("%s: after 0.5 s: %.2f empty, %.2f full. Max rates %.1f / %.1f deg/s\n",
               Hull(s).name, a, b, empty.rate, full.rate);
    }
}
