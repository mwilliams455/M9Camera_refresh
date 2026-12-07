#include "session.h"

#include <array>
#include <cmath>
#include <cstdio>
#include <limits>

using m10r_amaze1a::Session;

static bool matchesReference(double value) {
    const auto expected = std::llround(std::clamp(value, 0.0, 65535.0));
    if (Session::roundNonnegative16(value) == expected) return true;
    std::fprintf(stderr, "RGB16 mismatch at %a, expected %lld\n", value, expected);
    return false;
}

int main() {
    const double infinity = std::numeric_limits<double>::infinity();
    for (int code = 0; code <= 65535; ++code) {
        const double half = code + 0.5;
        for (double value : {std::nextafter(half, -infinity), half, std::nextafter(half, infinity), double(code)}) {
            if (!matchesReference(value)) return 1;
        }
    }
    for (double value : {-std::numeric_limits<double>::max(), std::nextafter(0.0, -infinity),
                         std::nextafter(65535.0, infinity), std::numeric_limits<double>::max()}) {
        if (!matchesReference(value)) return 1;
    }

    // Exercise the photographic row writer on nonfinite data in each source plane.
    const float invalid = std::numeric_limits<float>::infinity();
    for (int channel = 0; channel < 3; ++channel) {
        for (float value : {-invalid, invalid, std::numeric_limits<float>::quiet_NaN()}) {
            for (int column : {16, 32, 47}) {
                Session session(64, 64, 0, 1.0, 0.125, 16.0, 1);
                session.nextRow = 32;
                constexpr int row = 17;
                session.rRows[row] = session.red.data() + row * session.width;
                session.gRows[row] = session.green.data() + row * session.width;
                session.bRows[row] = session.blue.data() + row * session.width;
                std::array<float*, 3> planes = {session.rRows[row], session.gRows[row], session.bRows[row]};
                planes[channel][column] = value;
                std::array<uint16_t, 96> rgb{};
                try {
                    session.interiorRow(row, rgb.data());
                } catch (const std::runtime_error& error) {
                    if (std::string(error.what()) == "AMAZE1A nonfinite reconstruction") continue;
                    throw;
                }
                std::fprintf(stderr, "Nonfinite sample accepted at channel %d, column %d\n", channel, column);
                return 1;
            }
        }
    }
    std::puts("RGB16 rounding boundaries and nonfinite rejection passed");
}
