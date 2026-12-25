// M10RTILES502: the tiled noise step against noiseReduce(), its definition.
//   exact502 CASES SEED
// The noise measurements must be equal. A pixel's colour value may be one level away, at most once
// in ten million values (about once in a hundred million was seen). Nothing outside the picture may
// change, and a tile may only leave the colour filter out where it does nothing.
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>
#include <vector>
#include "m10rDetail4A.h"

namespace detail = m10r_detail4a;
namespace {
struct Random {
    uint64_t s;
    uint32_t next() {
        uint64_t z = (s += 0x9E3779B97F4A7C15ull);
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        return uint32_t((z ^ (z >> 31)) >> 32);
    }
    int below(int n) { return int(next() % uint32_t(n)); }
    double unit() { return next() / 4294967296.0; }
    double between(double a, double b) { return a + (b - a) * unit(); }
    template<class T> T of(std::initializer_list<T> v) { return v.begin()[below(int(v.size()))]; }
};
int failures = 0;
void fail(int i, const char* what) { if (++failures < 20) std::printf("case %d: %s\n", i, what); }
template<class T, size_t N> bool same(const T (&a)[N], const T (&b)[N]) { return std::memcmp(a, b, sizeof a) == 0; }

// Every residual there is: how close its histogram step comes to the next one. Rounding moves a
// residual by less than 1e-11 of a step either way (nine values up to 255 and steps up to 4096, in
// doubles), so whole numbers give the same step wherever this distance is larger.
void residuals() {
    for (int c = 0; c < 3; ++c) {
        const double step = detail::residualStep502(c);
        double nearest = 1.0;
        for (int64_t v = 1; v * step < detail::HIST; ++v) {
            const double q = double(v) * step;
            nearest = std::min(nearest, std::fabs(q - std::nearbyint(q)));
        }
        std::printf("plane %d nearest residual %.2e of a step\n", c, nearest);
        if (!(nearest > 1e-10)) fail(-1, "a residual lies too close to the next histogram step");
    }
    const double exact[3][3] = {{0.299, 0.587, 0.114}, {-0.168736, -0.331264, 0.5}, {0.5, -0.418688, -0.081312}};
    const int32_t* const whole[3] = {detail::LUMA502, detail::CB502, detail::CR502};
    for (int c = 0; c < 3; ++c) for (int k = 0; k < 3; ++k)
        if (std::fabs(whole[c][k] * (c == 0 ? 1e-3 : 3.2e-5) - exact[c][k]) > 1e-15) fail(-1, "whole numbers of the colour curve");
}
}  // namespace

int main(int argc, char** argv) {
    const int cases = argc > 1 ? std::atoi(argv[1]) : 600;
    const uint64_t seed = argc > 2 ? std::strtoull(argv[2], nullptr, 10) : 1;
    residuals();
    int64_t values = 0, different = 0, left = 0, filtered = 0, onePlane = 0;
    for (int i = 0; i < cases; ++i) {
        Random r{seed * 1000003 + uint64_t(i)};
        const bool large = i % 3 == 0;   // several tiles
        const int w = large ? 700 + r.below(1500) : 5 + r.below(700), h = large ? 600 + r.below(900) : 5 + r.below(500);
        const int stride = w * 4 + r.of({0, 0, 4, 13, 64});
        std::vector<uint8_t> input(size_t(h) * stride);
        const int kind = r.below(6), base = r.below(256);
        const double noise = r.between(0, 14), slope = r.between(0, 255);
        const int lampX = r.below(w), lampY = r.below(h), lamp = 20 + r.below(200);
        for (int y = 0; y < h; ++y) for (int k = 0; k < stride; ++k) {
            double scene = base;
            const int x = k / 4;
            if (kind == 1) scene += slope * x / w;
            if (kind == 2) scene = (k / 160 + y / 23) & 1 ? 230 : 15;
            if (kind >= 4) scene = std::abs(x - lampX) < lamp && std::abs(y - lampY) < lamp ? 210 : 25;   // a lamp at night
            const double grain = noise * (r.unit() + r.unit() - 1) * (kind >= 4 && scene < 100 ? 0.6 : 2);
            input[size_t(y) * stride + k] = uint8_t(std::max(0.0, std::min(255.0, scene + grain)));
            if (kind == 3 && k % 4 && k % 4 < 3) input[size_t(y) * stride + k] = input[size_t(y) * stride + k - k % 4];   // grey
            if (kind == 5 && k % 4 == 2) input[size_t(y) * stride + k] = uint8_t(scene);   // blue has no noise
        }
        detail::Options o;
        o.threads = 1 + r.below(8);
        o.bandRows = r.of({64, 64, 31, 512});
        if (r.below(3)) {
            o.lumaRadius = r.of({2, 2, 1, 3, 8}); o.chromaRadius = r.of({6, 6, 1, 3, 16});
            o.lumaK = r.between(.2, 2); o.lumaKeep = r.unit(); o.chromaK = r.between(.5, 4);
            o.lumaGate = r.of({0.0, 1.5, 1e6});
            o.chromaKneeLo = r.of({0.0, 1.5, .4, 1e6}); o.chromaKneeHi = o.chromaKneeLo + r.between(1e-6, 3);
        }
        auto was = input, now = input;
        detail::Stats a, b;
        detail::noiseReduce(was.data(), w, h, stride, o, a);
        detail::noiseReduceTiles502(now.data(), w, h, stride, o, b);
        if (!same(a.sigmaY, b.sigmaY) || !same(a.sigmaCb, b.sigmaCb) || !same(a.sigmaCr, b.sigmaCr) || !same(a.samplesY, b.samplesY)
                || a.lumaNrApplied != b.lumaNrApplied || a.chromaNrApplied != b.chromaNrApplied) fail(i, "noise measurement");
        for (int y = 0; y < h; ++y) for (int k = 0; k < stride; ++k) {
            const size_t at = size_t(y) * stride + k;
            const int off = std::abs(int(was[at]) - int(now[at]));
            if (k >= 4 * w ? now[at] != input[at] : k % 4 == 3 ? off != 0 : off > 1) fail(i, k >= 4 * w ? "padding" : "pixel");
            different += off != 0;
        }
        values += int64_t(w) * h * 3;
        if (b.chromaNrApplied) { filtered += b.colourTiles; left += b.tiles - b.colourTiles; }
        if (b.colourTiles > b.tiles || (!b.chromaNrApplied && b.colourTiles)) fail(i, "tile count");
        const auto acts = [&](const double* s) { return *std::max_element(s, s + detail::NB) > o.chromaKneeLo; };
        onePlane += b.colourTiles > 0 && acts(b.sigmaCb) != acts(b.sigmaCr);
    }
    std::printf("%d cases, %lld values, %lld one level away; colour filtered in %lld tiles, left out in %lld, one plane alone in %lld cases\n",
                cases, (long long)values, (long long)different, (long long)filtered, (long long)left, (long long)onePlane);
    if (different > 1 + values / 10000000) fail(-1, "too many values differ");
    if (cases >= 60 && (!filtered || !left || !onePlane)) fail(-1, "a case the check needs never came up");
    std::printf(failures ? "FAIL (%d)\n" : "PASS\n", failures);
    return failures != 0;
}
