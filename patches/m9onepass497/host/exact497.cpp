// M9ONEPASS497 and NOISEWIDE497 exactness check. Usage: exact497 [--rounds N] [--seed N] [--no-memory]
// 1. The single pass gives every pixel and count of sharpening, colour preparation and the colour blocks one after the
//    other, and leaves the camera picture as it was.
// 2. The sharpening's quotient equals the 64-bit division for every kind of operand it can meet.
// 3. The 50 MP noise route gives every sample and count of the frozen scalar reference, also where a value sits on the
//    boundary between two results.
// 4. When memory runs out at any allocation, the result is complete or nothing has been touched.
#include "m9color_jni.cpp"
#include <cstdio>
#include <cstring>
#include <new>

extern "C" int m9_noisecancel1b_apply(uint16_t*, int, int, const double*, const double*, int, int, double, double*);
extern "C" int m9_noisecancel1b_apply_scalar_reference(uint16_t*, int, int, const double*, const double*, int, int,
                                                       double, double*);

static std::atomic<long> allocationsLeft{-1};    // negative: no limit
#ifndef NO_MEMORY_TEST
void* operator new(size_t size) {
    if (allocationsLeft.load() >= 0 && allocationsLeft.fetch_sub(1) <= 0) throw std::bad_alloc();
    if (void* p = std::malloc(size ? size : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, size_t) noexcept { std::free(p); }
#endif

static uint64_t state = 497;
static uint64_t next() { state ^= state << 13; state ^= state >> 7; state ^= state << 17; return state; }
static double unit() { return double(next() >> 11) * 0x1p-53; }
static int pick(int n) { return int(next() % uint64_t(n)); }
static int failures = 0;
static void report(bool same, const char* what) {
    failures += !same;
    if (!same) std::printf("DIFFERENT: %s\n", what);
}

static ColorContext photo(int kind) {
    ColorContext c;
    c.cw = {0.5966029763221741, 1.0, 0.31707900762557983};
    c.camToPp = {1.3420093757961993, -0.02296678200312906, 0.7011454635325375, -0.027857244780090693, 1.0738609791802076,
                 -0.18052484060858187, -0.07903637003159983, -0.5469786148866258, 5.026451601555133};
    c.ppToM9 = {1.2091649602547805, -0.061163138070919915, -0.14800182218386052, 0.027074059965004716, 0.913699351940279,
                0.059226588094716495, 0.009973482516052956, 0.5561433170597594, 0.4338832004241881};
    if (kind == 1) {
        c.cw = {1, 1, 1};
        c.camToPp = c.ppToM9 = {1, 0, 0, 0, 1, 0, 0, 0, 1};
    }
    if (kind >= 2) {
        c.cw = {.3 + unit(), .3 + unit(), .3 + unit()};
        for (double& v : c.camToPp) v = 3 * unit() - 1;
        for (double& v : c.ppToM9) v = 2 * unit() - .6;
    }
    c.hueDivisions = 6;
    c.satDivisions = 3;
    for (int i = 0; i < 18; ++i) for (double v : {0.0, 1.0, 1.0}) c.hsm.push_back(v);
    if (kind == 3) c.hsm[size_t(3 * pick(18) + 1)] = 1.1;    // not an identity table: one pixel at a time
    c.settleHsm486();
    for (int i = 0; i < 2048; ++i) c.curve[size_t(i)] = uint8_t(std::min(255, int(255 * std::pow(i / 2047., 1 / 2.2) + .5)));
    c.goldenBrowns418 = pick(2);
    c.oranges423 = pick(2);
    if (pick(4) == 0) c.yellowLift468 = .5 * unit();
    c.yellowReach521 = 20 * c.yellowLift468;   // M9PHONECOLOUR521: 0 to 10 codes
    const int modes[] = {0, 0, 0, 0, 9, 10, 11, 12, 1, 2, 4};
    c.skyChromaMode1A = modes[pick(11)];
    return c;
}

// A picture with flat parts, noise, sharp edges, clipped spots and black spots.
static std::vector<uint16_t> picture(int w, int h, int top) {
    std::vector<uint16_t> rgb(size_t(w) * h * 3);
    const int kind = pick(5), block = 3 + pick(60), noise = pick(4) ? 1 + pick(60) : 1 + top / (4 + pick(60));
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        int64_t base = int64_t(uint64_t((x / block) * 7919 + (y / block) * 104729 + kind) % 997) * top / 1100;
        if (kind == 1) base = int64_t(x + y) * top / (w + h);
        if (kind == 2) base = pick(top + 1);
        if (kind == 3 && (x + y) % 17 == 0) base = top;
        if ((x * 31 + y * 17) % 911 == 0) base = 0;
        const int64_t parts[3] = {50 + int64_t(x / 40 % 4) * 17, 100, 30 + int64_t(y / 30 % 4) * 25};
        for (int k = 0; k < 3; ++k)
            rgb[(size_t(y) * w + x) * 3 + k] = uint16_t(std::clamp<int64_t>(base * parts[k] / 100 + pick(noise) - noise / 2, 0, top));
    }
    return rgb;
}

struct Settings {
    ColorContext context;
    int w, h, slot, level, rotation, workers;
    double gain, cb, cr;
    std::vector<uint16_t> camera;
};
static Settings settings() {
    Settings s;
    s.context = photo(pick(4));
    const bool wide = pick(6) == 0;
    s.w = wide ? 500 + pick(700) : 1 + pick(330);
    s.h = 1 + pick(pick(3) ? 200 : 70);
    s.slot = pick(13);
    s.level = pick(5);
    s.rotation = 90 * pick(4);
    s.workers = 1 + pick(8);
    s.gain = pick(5) ? .3 + 3 * unit() : 32767.5 / 16383;
    s.cb = pick(3) ? 1 - .3 * unit() : 1;
    s.cr = pick(3) ? 1 - .3 * unit() : 1;
    s.camera = picture(s.w, s.h, pick(3) ? 65535 : 3000 + pick(60000));
    return s;
}

struct Output {
    std::vector<uint8_t> bitmap;
    int64_t counts[3] = {0, 0, 0};
    double sharp[4] = {0, 0, 0, 0};
    uint32_t stride = 0;
    bool operator==(const Output& o) const {
        return bitmap == o.bitmap && !std::memcmp(counts, o.counts, sizeof counts) && !std::memcmp(sharp, o.sharp, sizeof sharp);
    }
};
static Output blank(const Settings& s) {
    const bool turned = s.rotation == 90 || s.rotation == 270;
    Output o;
    o.stride = uint32_t(turned ? s.h : s.w) * 4 + 12;     // a row with padding, which must stay as it is
    o.bitmap.assign(size_t(o.stride) * (turned ? s.w : s.h), 0x5a);
    return o;
}

static Output threeSteps(const Settings& s) {
    Output o = blank(s);
    auto camera = s.camera;
    double stats[10] = {};
    int rc = s.level ? m9_sharp410_rgb(camera.data(), s.w, s.h, s.slot, s.level, 3, stats) : 0;
    for (int k = 0; k < 4; ++k) o.sharp[k] = stats[k];
    rc |= trialPrepareInPlace(s.context, reinterpret_cast<jshort*>(camera.data()), s.w, s.h, s.gain);
    if (rc) { std::printf("the three steps refused\n"); ++failures; }
    ColorContext c = s.context;
    c.colourTrialPrepared = true;
    c.chromaTable489 = chromaTableFor489(c, s.cb, s.cr);
    std::vector<jint> argb(size_t(s.w) * 384);
    for (int y0 = 0; y0 < s.h; y0 += 384) {
        std::atomic<int> row{0};
        int64_t counts[3] = {}, a, b;
        colourRenderClaimedRows477(c, reinterpret_cast<const jshort*>(camera.data()) + size_t(y0) * s.w * 3, std::min(384, s.h - y0),
                                   s.w, argb.data(), o.bitmap.data(), o.stride, y0, s.h, 1.0, s.cb, s.cr, s.rotation, row, counts, a, b);
        for (int k = 0; k < 3; ++k) o.counts[k] += counts[k];
    }
    return o;
}

static int onePass(const Settings& s, Output& o) {
    ColorContext c = s.context;
    c.colourTrialPrepared = true;
    c.chromaTable489 = chromaTableFor489(c, s.cb, s.cr);
    onepass497::Result r;
    const int rc = onepass497::render({&s.context, &c, s.camera.data(), s.w, s.h, s.gain, s.cb, s.cr, s.slot, s.level,
                                       o.bitmap.data(), o.stride, s.rotation}, s.workers, r);
    for (int k = 0; k < 3; ++k) o.counts[k] = r.colour[k];
    o.sharp[0] = double(r.sharpness.considered);
    o.sharp[1] = double(r.sharpness.changed);
    o.sharp[2] = double(r.sharpness.limited);
    o.sharp[3] = double(r.sharpness.maxCorrection);
    return rc;
}

static void photos(int rounds) {
    int64_t pixels = 0, sharpened = 0, limited = 0;
    for (int round = 0; round < rounds; ++round) {
        const Settings s = settings();
        const auto before = s.camera;
        const Output expected = threeSteps(s);
        Output got = blank(s);
        const bool same = onePass(s, got) == 0 && got == expected && s.camera == before;
        if (!same) std::printf("round %d: %dx%d level %d slot %d rotation %d gain %.4f mode %d\n", round, s.w, s.h, s.level, s.slot,
                               s.rotation, s.gain, s.context.skyChromaMode1A);
        report(same, "single pass");
        pixels += int64_t(s.w) * s.h;
        sharpened += int64_t(got.sharp[1]);
        limited += int64_t(got.sharp[2]);
    }
    report(rounds < 50 || (sharpened > 1000 && limited > 10), "the photos did not exercise the sharpening");
    std::printf("single pass: %d photos, %lld pixels, %lld sharpened, %lld held at the top\n", rounds, (long long)pixels,
                (long long)sharpened, (long long)limited);
}

// One row, every pixel e to be sharpened to s, where s * peak is 65535 * e or next to it: the point where the original holds
// a pixel at the top, and counts it.
static void topLimit(int rounds) {
    constexpr int w = 300;
    const int divisors[] = {3, 5, 15, 17, 51, 85, 255, 257, 771, 1285};
    for (int round = 0; round < rounds; ++round) {
        const int a = divisors[pick(10)], b = 1 + pick(a - 1), k = 1 + pick(16383 / a);
        std::vector<int> table(2049, k * (a - b));
        std::vector<uint16_t> green(w, uint16_t(k * b)), rgb(w * 3), out(w * 3);
        for (int x = 0; x < w; ++x) {
            const int peak = std::clamp(65535 / a * b + pick(3) - 1, 1, 65535), where = pick(3);
            for (int c = 0; c < 3; ++c) rgb[size_t(3 * x + c)] = uint16_t(c == where ? peak : pick(peak + 1));
        }
        m9sharp410::BandTotals ta, tb;
        constexpr int border = m9sharp410::kBorder;
        out = rgb;
        for (int x = border; x < w - border; x += onepass497::kRun)
            onepass497::sharpenRun(rgb.data() + 3 * x, green.data() + x, green.data() + x, green.data() + x,
                                   std::min(onepass497::kRun, w - border - x), table.data(), out.data() + 3 * x, tb);
        m9sharp410::sharpenRow(rgb.data(), w, 0, green.data(), green.data(), green.data(), table.data(), ta);
        report(rgb == out && ta.changed == tb.changed && ta.limited == tb.limited && ta.maxCorrection == tb.maxCorrection,
               "sharpening at the top");
    }
}

static void quotients(int rounds) {
    int64_t tried = 0, wrong = 0;
    const auto one = [&](int32_t p, int32_t num, int32_t den) {
        const int32_t want = int32_t((uint64_t(p) * uint64_t(num) + uint64_t(den) / 2) / uint64_t(den));
        wrong += onepass497::scaled(p, num, den, float(num) / float(den)) != want;
        ++tried;
    };
    for (int32_t e = 1; e <= 16383; ++e) for (int k = 0; k < 40 * rounds; ++k) {
        const int32_t s = pick(3) ? std::clamp(e + pick(2049) - 1024, 0, 16383) : pick(16384);
        const int64_t top = s ? std::min<int64_t>(65535, int64_t(65535) * e / s) : 65535;
        one(k == 0 ? 0 : k == 1 ? int32_t(top) : pick(int(top) + 1), s, e);
    }
    for (int32_t peak = 1; peak <= 65535; ++peak) for (int k = 0; k < 8 * rounds; ++k) one(k ? pick(peak + 1) : peak, 65535, peak);
    report(wrong == 0, "sharpening quotient");
    std::printf("quotients: %lld tried, %lld wrong\n", (long long)tried, (long long)wrong);
}

struct Noise {
    int w, h, mw, mh;
    double profile[6], scale = 0;
    std::vector<double> gains;
    std::vector<uint16_t> rgb;
};
static Noise noise(bool small = false) {
    Noise n;
    n.w = 4097 + pick(small ? 40 : pick(3) ? 300 : 4096);
    n.h = small ? 8 : pick(3) ? 8 + pick(130) : 258 + pick(200);   // from 258 rows on, several workers share them
    n.mw = pick(4) ? 2 + pick(16) : 1;
    n.mh = pick(4) ? 2 + pick(12) : 1;
    const int kind = pick(6);
    for (int k = 0; k < 6; ++k) n.profile[k] = k % 2 ? 1e-5 * unit() : 3e-3 * unit();
    if (kind == 0) for (double& v : n.profile) v = 0;
    if (kind == 1) for (double& v : n.profile) v = pick(2) ? unit() : 0;
    if (kind == 2) for (double& v : n.profile) v *= 1e-4;
    n.gains.resize(size_t(n.mw) * n.mh * 4);
    const bool flat = pick(5) == 0;
    for (double& g : n.gains) n.scale = std::max(n.scale, g = flat ? 1 : .6 + 2 * unit());
    if (pick(3) == 0) n.scale *= 1 + unit();
    n.rgb = picture(n.w, n.h, 65535);
    // Clipped patches, and samples at the ends of the range the filter uses.
    for (int patch = pick(4); patch > 0; --patch) {
        const int x0 = pick(n.w), x1 = std::min(n.w, x0 + 1 + pick(900)), y0 = pick(n.h), y1 = std::min(n.h, y0 + 1 + pick(20));
        for (int y = y0; y < y1; ++y) std::fill_n(n.rgb.begin() + (long(y) * n.w + x0) * 3, (x1 - x0) * 3, uint16_t(65535));
    }
    const uint16_t ends[] = {7, 8, 9, 10, 65525, 65526, 65527, 65528};
    for (int x = 1; x < n.w; x += 5) {
        // Flat round the pixel, so that only the limit decides.
        const int y = 1 + pick(n.h - 2), end = pick(8), level = ends[end], inside = end < 4 ? 24 : 65510;
        for (int dy = -1; dy <= 1; ++dy) for (int dx = -1; dx <= 1; ++dx) if (x + dx < n.w)
            for (int c = 0; c < 3; ++c) n.rgb[(size_t(y + dy) * n.w + x + dx) * 3 + c] = uint16_t(inside + pick(3));
        n.rgb[(size_t(y) * n.w + x) * 3 + pick(3)] = uint16_t(level);
    }
    // One neighbour of an otherwise quiet pixel stands out in red or blue: the limit on the neighbours' spread decides.
    if (small && pick(2)) for (int x = 2; x < n.w - 2; x += 4) for (int y = 1; y < n.h - 1; y += 4) {
        const int level = 500 + pick(60000), c = 2 * pick(2);
        for (int dy = -1; dy <= 1; ++dy) for (int dx = -1; dx <= 1; ++dx) for (int k = 0; k < 3; ++k)
            n.rgb[(size_t(y + dy) * n.w + x + dx) * 3 + k] = uint16_t(level + pick(3));
        n.rgb[(size_t(y) * n.w + x) * 3 + c] = uint16_t(level + 3 + pick(4));
        n.rgb[(size_t(y) * n.w + x + (pick(2) ? 1 : -1)) * 3 + c] = uint16_t(level + 60 + pick(300));
    }
    return n;
}
static void noiseStep(int rounds) {
    int64_t changed = 0;
    for (int round = 0; round < rounds; ++round) {
        const Noise n = noise();
        auto a = n.rgb, b = n.rgb;
        double sa[14] = {}, sb[14] = {};
        bool same = !m9_noisecancel1b_apply_scalar_reference(a.data(), n.w, n.h, n.profile, n.gains.data(), n.mw, n.mh, n.scale, sa)
                && !m9_noisecancel1b_apply(b.data(), n.w, n.h, n.profile, n.gains.data(), n.mw, n.mh, n.scale, sb) && a == b;
        for (int i : {0, 1, 2, 3, 4, 6, 7}) same &= sa[i] == sb[i];
        same &= std::abs(sa[5] - sb[5]) < 1e-11 && std::abs(sa[8] - sb[8]) <= 1e-9 * std::max(1.0, sa[8]);
        if (!same) std::printf("round %d: %dx%d map %dx%d changed %.0f %.0f means %.17g %.17g, %.17g %.17g\n", round, n.w, n.h, n.mw, n.mh,
                               sa[1], sb[1], sa[5], sb[5], sa[8], sb[8]);
        report(same, "50 MP noise step");
        changed += int64_t(sb[1]);
    }
    report(rounds < 5 || changed > 1000, "the noise step did nothing");
    std::printf("50 MP noise step: %d pictures, %lld samples changed\n", rounds, (long long)changed);
}

// Random pictures almost never bring a value within 1e-9 of a rounding boundary or of one of the filter's limits. So the
// reference is asked where one sample changes as the noise level rises, down to two neighbouring numbers, and both are compared.
static void boundaries(int rounds) {
    int found = 0, tried = 0;
    for (; found < rounds && tried < 20 * rounds; ++tried) {
        Noise n = noise(true);
        const int which = pick(6);     // the slope or the offset of one colour
        const auto reference = [&](double v) {
            n.profile[which] = v;
            auto out = n.rgb;
            double stats[14] = {};
            m9_noisecancel1b_apply_scalar_reference(out.data(), n.w, n.h, n.profile, n.gains.data(), n.mw, n.mh, n.scale, stats);
            return out;
        };
        for (double& v : n.profile) v = pick(3) ? 0 : v * std::pow(10, -5 * unit());
        double low = std::pow(10, -9 + 5 * unit()), high = low * (1.5 + 20 * unit());
        const auto first = reference(low), last = reference(high);
        // A sample that rises or falls by many steps at once has usually met the limit on its neighbours' spread.
        const int least = pick(2) ? 1 : 4 + pick(60);
        size_t at = size_t(pick(int(first.size())));
        for (size_t k = 0; k < first.size() && std::abs(first[at] - last[at]) < least; ++k) at = (at + 1) % first.size();
        if (first[at] == last[at]) continue;
        ++found;
        for (double middle; (middle = low + (high - low) / 2) > low && middle < high;)
            (reference(middle)[at] == first[at] ? low : high) = middle;
        for (double v : {std::nextafter(low, 0.0), low, high, std::nextafter(high, 1.0)}) {
            const auto expected = reference(v);
            auto got = n.rgb;
            double stats[14] = {};
            report(m9_noisecancel1b_apply(got.data(), n.w, n.h, n.profile, n.gains.data(), n.mw, n.mh, n.scale, stats) == 0
                           && got == expected, "50 MP noise step at a boundary");
        }
    }
    report(found == rounds, "too few boundaries found");
    std::printf("noise boundaries: %d found in %d searches\n", found, tried);
}

static void memory(int rounds) {
#ifndef NO_MEMORY_TEST
    int refusedPhoto = 0, refusedNoise = 0, complete = 0;
    for (int round = 0; round < rounds; ++round) {
        Settings s = settings();
        s.workers = 1 + pick(4);
        const auto before = s.camera;
        const Output expected = threeSteps(s), untouched = blank(s);
        ColorContext c = s.context;
        c.colourTrialPrepared = true;
        c.chromaTable489 = chromaTableFor489(c, s.cb, s.cr);
        for (int limit = 0; limit < 60; ++limit) {
            Output got = blank(s);
            onepass497::Result r;
            allocationsLeft = limit;
            const int rc = onepass497::render({&s.context, &c, s.camera.data(), s.w, s.h, s.gain, s.cb, s.cr, s.slot, s.level,
                                               got.bitmap.data(), got.stride, s.rotation}, s.workers, r);
            allocationsLeft = -1;
            report(s.camera == before && got.bitmap == (rc ? untouched.bitmap : expected.bitmap), "single pass out of memory");
            (rc ? refusedPhoto : complete)++;
        }
    }
    for (int round = 0; round < rounds; ++round) {
        const Noise n = noise();
        auto a = n.rgb;
        double sa[14] = {}, sb[14] = {};
        m9_noisecancel1b_apply_scalar_reference(a.data(), n.w, n.h, n.profile, n.gains.data(), n.mw, n.mh, n.scale, sa);
        for (int limit = 0; limit < 90; limit += 1 + limit / 12) {
            auto b = n.rgb;
            allocationsLeft = limit;
            const int rc = m9_noisecancel1b_apply(b.data(), n.w, n.h, n.profile, n.gains.data(), n.mw, n.mh, n.scale, sb);
            allocationsLeft = -1;
            report(b == (rc ? n.rgb : a), "noise step out of memory");
            (rc ? refusedNoise : complete)++;
        }
    }
    report(refusedPhoto > 0 && refusedNoise > 0 && complete > 0, "memory never ran out");
    std::printf("out of memory: %d and %d refusals, %d completed\n", refusedPhoto, refusedNoise, complete);
#else
    (void)rounds;
#endif
}

int main(int argc, char** argv) {
    int rounds = 300;
    bool testMemory = true;
    for (int i = 1; i < argc; ++i) {
        if (!std::strcmp(argv[i], "--rounds")) rounds = std::atoi(argv[++i]);
        else if (!std::strcmp(argv[i], "--seed")) state = 497 + 1000003ull * uint64_t(std::atoi(argv[++i]));
        else if (!std::strcmp(argv[i], "--no-memory")) testMemory = false;
    }
    photos(rounds);
    topLimit(rounds);
    quotients(1 + rounds / 300);
    noiseStep(1 + rounds / 6);
    boundaries(1 + rounds / 8);
    if (testMemory) memory(1 + rounds / 60);
    std::puts(failures ? "FAILED" : "ALL_EXACT");
    return failures != 0;
}
