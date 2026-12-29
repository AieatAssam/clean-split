#pragma once
#include "Rules.h"
#include <cmath>
#include <algorithm>

namespace ob {
// Angular rate in degrees/s and maximum change of rate in degrees/s².
// Thrusters scale with hull size. Payload sits farther from the centre
// of rotation than tank propellant, so each tonne costs more torque.
struct Steering {
    double rate, torque;
    explicit Steering(const State& s) {
        const auto& hull = Hull(s);
        const double nominal = hull.dry + hull.tank;
        const double inertia = (hull.dry + s.fuel + 1.35 * Load(s)) / nominal;
        const double authority = std::clamp(std::sqrt(hull.accel / 4.2) / inertia, .26, 1.12);
        rate = 76 * std::sqrt(authority);
        torque = 215 * authority;
    }

    double TargetRate(double angle) const {
        // Reserve both braking distance and a short settling interval.
        // This eases into a fine cut without oscillating across the mark.
        const double cushion = torque * .13;
        return std::min(rate, std::sqrt(cushion * cushion + 2 * torque * angle) - cushion);
    }
};
}
