// FASTERFULLRES486 exactness check. Usage: exact486 [--full]
// 1. The identity-table shortcut gives every bit of the table lookup, per pixel and per frame.
// 2. The quiet-colour noise step gives every sample and count of the frozen scalar reference.
// The table lookup and the reference are compiled from the same source tree.
#include "m9color_jni.cpp"
#include <cstdio>
#include <cstring>

extern "C" int m9_noisecancel1b_apply(uint16_t*, int, int, const double*, const double*, int, int, double, double*);
extern "C" int m9_noisecancel1b_apply_scalar_reference(uint16_t*, int, int, const double*, const double*, int, int,
                                                       double, double*);

static uint64_t state = 486;
static uint64_t next() { state ^= state << 13; state ^= state >> 7; state ^= state << 17; return state; }
static double unit() { return double(next() >> 11) * 0x1p-53; }

static ColorContext context(int hues, int sats) {
    // White-balance point and matrices from an M9 photo at about 2,900 K.
    ColorContext c;
    c.cw = {0.5966029763221741, 1.0, 0.31707900762557983};
    c.camToPp = {1.3420093757961993, -0.02296678200312906, 0.7011454635325375, -0.027857244780090693, 1.0738609791802076,
                 -0.18052484060858187, -0.07903637003159983, -0.5469786148866258, 5.026451601555133};
    c.ppToM9 = {1.2091649602547805, -0.061163138070919915, -0.14800182218386052, 0.027074059965004716, 0.913699351940279,
                0.059226588094716495, 0.009973482516052956, 0.5561433170597594, 0.4338832004241881};
    c.hueDivisions = hues;
    c.satDivisions = sats;
    for (int i = 0; i < hues * sats; ++i) for (double v : {0.0, 1.0, 1.0}) c.hsm.push_back(v);
    return c;
}

static int tableShortcut(bool full) {
    const int count = full ? 20000000 : 3000000;
    int bad = 0;
    for (auto size : {std::pair<int, int>{90, 30}, {2, 2}, {36, 8}}) {
        const ColorContext lookup = context(size.first, size.second);
        ColorContext quick = lookup;
        quick.settleHsm486();
        if (lookup.identityHsm486 || !quick.identityHsm486) return 1;
        const double edges[] = {0.0, 1.0, 0.5, 1e-300, 1e-13, 1e-12, 0x1p-53, 1 - 0x1p-53, 1.0 / 3, 1.0 / 65535};
        for (int i = 0; i < count; ++i) {
            double p[3] = {unit(), unit(), unit()};
            const int kind = int(next() % 8);
            if (kind == 0) p[1] = p[0];
            if (kind == 1) p[2] = p[1];
            if (kind == 2) p[1] = p[0] + (unit() - .5) * 1e-12;              // around the grey test
            if (kind == 3) for (double& v : p) v = edges[next() % 10];
            if (kind == 4) p[next() % 3] = edges[next() % 10];
            if (kind == 5) { p[0] = 1; p[1] = unit() * 1e-15; p[2] = p[1] + unit() * 1e-16; }  // hue just under 6
            for (double& v : p) v = std::min(1.0, std::max(0.0, v));
            double a[3], b[3];
            applyHsm(p[0], p[1], p[2], lookup, a);
            applyHsm(p[0], p[1], p[2], quick, b);
            if (std::memcmp(a, b, sizeof a)) ++bad;
        }
        ColorContext changed = lookup;
        changed.hsm[changed.hsm.size() - 2] = 1 + 0x1p-52;
        changed.settleHsm486();
        if (changed.identityHsm486) return 1;
    }
    std::printf("identity table: %d pixels x 3 table sizes, %d differ\n", count, bad);
    return bad != 0;
}

static std::vector<uint16_t> scene(int w, int h) {
    std::vector<uint16_t> rgb(size_t(w) * h * 3);
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        int base = 1500 + (x * 5 + y * 3) % 30000;
        if (((x / 90) + (y / 70)) % 5 == 0) base /= 4;
        if ((x + y) % 131 == 0) base = 65535;
        if ((x / 7 * y) % 977 == 0) base = 0;
        const int noise = (x / 200 + y / 200) % 4 == 0 ? 0 : 1 + base / 40;
        const int parts[3] = {60 + 20 * ((x / 300) % 3), 100, 32 + 15 * ((y / 300) % 3)};
        for (int k = 0; k < 3; ++k)
            rgb[(size_t(y) * w + x) * 3 + k] = uint16_t(std::clamp(base * parts[k] / 100
                    + (noise ? int(next() % (2 * noise + 1)) - noise : 0), 0, 65535));
    }
    return rgb;
}

static int preparedFrames(bool full) {
    int bad = 0;
    for (auto size : {std::pair<int, int>{full ? 8192 : 1024, 768}, {1031, 777}, {64, 3}}) {
        const int w = size.first, h = size.second;
        const ColorContext lookup = context(90, 30);
        ColorContext quick = lookup;
        quick.settleHsm486();
        auto a = scene(w, h), b = a;
        const bool failed = trialPrepareInPlace(lookup, reinterpret_cast<jshort*>(a.data()), w, h, 1.7)
                || trialPrepareInPlace(quick, reinterpret_cast<jshort*>(b.data()), w, h, 1.7);
        const bool same = !failed && a == b;
        std::printf("prepared frame %dx%d: %s\n", w, h, same ? "identical" : "DIFFERENT");
        bad += !same;
    }
    return bad;
}

static int noiseStep(bool full) {
    int bad = 0;
    const double profile[6] = {.00135, 6.7e-6, .00134, 6.1e-6, .00137, 6.8e-6};
    for (auto size : {std::pair<int, int>{full ? 8192 : 2048, 780}, {4097, 300}, {1000, 777}, {9, 8}}) {
        for (auto map : {std::pair<int, int>{17, 13}, {1, 1}}) {
            const int w = size.first, h = size.second, mw = map.first, mh = map.second;
            std::vector<double> gains(size_t(mw) * mh * 4);
            double scale = 0;
            for (double& g : gains) scale = std::max(scale, g = 1 + unit());
            auto a = scene(w, h), b = a;
            double sa[14] = {}, sb[14] = {};
            const bool failed = m9_noisecancel1b_apply_scalar_reference(a.data(), w, h, profile, gains.data(), mw, mh, scale, sa)
                    || m9_noisecancel1b_apply(b.data(), w, h, profile, gains.data(), mw, mh, scale, sb);
            bool same = !failed && a == b;
            for (int i : {0, 1, 2, 3, 4, 6, 7}) same &= sa[i] == sb[i];
            same &= std::abs(sa[5] - sb[5]) < 1e-11 && std::abs(sa[8] - sb[8]) < 1e-8;   // means, summed in another order
            if (w > 1000 && mw > 1) same &= sb[1] > 0;                                   // the filter did act
            std::printf("noise step %dx%d, %dx%d shading map: %.0f samples changed, %s\n", w, h, mw, mh, sb[1],
                        same ? "identical" : "DIFFERENT");
            bad += !same;
        }
    }
    return bad;
}

int main(int argc, char** argv) {
    const bool full = argc > 1 && !std::strcmp(argv[1], "--full");
    const int bad = tableShortcut(full) + preparedFrames(full) + noiseStep(full);
    std::puts(bad ? "FAILED" : "ALL_EXACT");
    return bad != 0;
}
