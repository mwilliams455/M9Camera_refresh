// COLOURRUNS489 exactness check.
// Usage: exact489 [--quick] [preparation|chroma|blocks|scaling|demosaic]
// Every step 4.89 made faster must give each byte the slower code gave. The references are the
// scalar kernels that are still in the source tree, or 4.88's loops copied below. Frames are
// synthetic; several are built so that samples land exactly on rounding ties.
#include "m9color_jni.cpp"
#include <cstdio>
#include <cstring>

extern "C" int phase_noise_gpu476_finalize(const uint16_t*, const float*, const uint8_t*, int, int, const float*, int, int,
                                           uint16_t*, int, double*);

static int failures = 0, cases = 0;
static void report(bool same, const char* what) {
    ++cases;
    failures += !same;
    if (!same) std::printf("DIFFERENT: %s\n", what);
}
static uint64_t state = 489;
static uint64_t next() { state ^= state << 13; state ^= state >> 7; state ^= state << 17; return state; }
static double unit() { return double(next() >> 11) * 0x1p-53; }
static int pick(int n) { return int(next() % uint64_t(n)); }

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
    if (kind == 2) {
        c.cw = {.3 + unit(), .3 + unit(), .3 + unit()};
        for (double& v : c.camToPp) v = 3 * unit() - 1;
        for (double& v : c.ppToM9) v = 2 * unit() - .6;
    }
    c.hueDivisions = 90;
    c.satDivisions = 30;
    for (int i = 0; i < 2700; ++i) for (double v : {0.0, 1.0, 1.0}) c.hsm.push_back(v);
    c.settleHsm486();
    for (int i = 0; i < 2048; ++i) c.curve[size_t(i)] = uint8_t(std::min(255, int(255 * std::pow(i / 2047., 1 / 2.2) + .5)));
    return c;
}

enum Scene { kPicture, kRandom, kGreys, kSmallSteps, kCheckers, kScenes };
static std::vector<uint16_t> frame(int w, int h, Scene scene, int top) {
    std::vector<uint16_t> rgb(size_t(w) * h * 3);
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) for (int k = 0; k < 3; ++k) {
        int64_t v = 0;
        if (scene == kPicture) {
            const int parts[3] = {60 + 20 * ((x / 60) % 3), 100, 32 + 15 * ((y / 50) % 3)};
            int base = top / 40 + (x * 5 + y * 3) % (top / 2);
            if (((x / 90) + (y / 70)) % 5 == 0) base /= 4;
            if ((x + y) % 131 == 0) base = top;
            if ((x / 7 * y) % 977 == 0) base = 0;
            v = int64_t(base) * parts[k] / 100 + pick(1 + base / 20) - base / 40;
        } else if (scene == kRandom) v = pick(top + 1);
        else if (scene == kGreys) v = (int64_t(y) * w + x) % (top + 1) + (x % 3 == 0 && k == pick(3));
        else if (scene == kSmallSteps) v = top / 2 + pick(41) - 20;
        else v = pick(2) ? top : 0;
        rgb[(size_t(y) * w + x) * 3 + k] = uint16_t(std::clamp<int64_t>(v, 0, top));   // never above the step's own range
    }
    return rgb;
}

// ---- colour preparation: trialPrepare (camera -> M9 one pixel at a time, then chroma.cpp)
static int64_t tiesSeen = 0;
static void preparation(bool quick) {
    for (int kind = 0; kind < 3; ++kind) for (int scene = 0; scene < kScenes; ++scene)
        for (auto size : {std::pair<int, int>{quick ? 517 : 2051, quick ? 131 : 400}, {258, 2}, {3, 3}, {2, 5}, {1, 4}, {256, 129}}) {
            const int w = size.first, h = size.second;
            // 32767.5 / 16383 turns every odd sample of the plain context into an exact tie.
            for (double gain : {1.0, kind == 1 ? 32767.5 / 16383 : 2.6 * unit() + .2}) {
                const ColorContext c = photo(kind);
                auto a = frame(w, h, Scene(scene), 65535);
                std::vector<uint16_t> b(a.size());
                const bool ran = !trialPrepare(c, reinterpret_cast<const jshort*>(a.data()), w, h, gain, b.data())
                        && !trialPrepareInPlace(c, reinterpret_cast<jshort*>(a.data()), w, h, gain);
                report(ran && prepareRunsApply489(c, gain) && a == b, "colour preparation");
            }
        }
    // The chroma step alone, on 14-bit samples, against the original per-pixel arithmetic.
    for (int round = 0; round < (quick ? 4 : 40); ++round) for (int scene = 0; scene < kScenes; ++scene) {
        const int w = 1026, h = 34;
        const auto q = frame(w, h, Scene(scene), RAW_MAX);
        std::vector<uint16_t> a(q.size()), b(q.size());
        for (int y = 1; y < h - 1; ++y)
            softenRow489(q.data() + size_t(y - 1) * w * 3, q.data() + size_t(y) * w * 3, q.data() + size_t(y + 1) * w * 3, w,
                         a.data() + size_t(y) * w * 3);
        const int rc = partial_chroma(q.data(), w, h, .25, b.data());
        report(!rc && std::equal(a.begin() + w * 3, a.end() - w * 3, b.begin() + w * 3), "chroma step");
    }
    // Every (dr, db) that makes a tie for some channel is rare in a picture, so walk them directly.
    for (int dr = -32766; dr <= 32766; dr += quick ? 601 : 43) for (int db = -32766; db <= 32766; ++db) {
        const int64_t z[3] = {7874ll * dr - 722ll * db, -2126ll * dr - 722ll * db, 9278ll * db - 2126ll * dr};
        for (int64_t v : z) tiesSeen += ((v % 40000) + 40000) % 40000 == 20000;
    }
}

// ---- colour block render: renderStripScalar and 4.76's pixel-by-pixel write
struct Look { int sky; bool browns, oranges; double yellow, cb, cr, reach = 0; };   // reach: M9PHONECOLOUR521

// The pair arithmetic of renderStripScalar after its tone curve.
static void pairAsBefore(const Look& l, int64_t yy0, int64_t yy1, int cb, int cr, int* rgb) {
    double cbModern = cb < 0 ? cb * l.cb : static_cast<double>(cb);
    double crModern = cr < 0 ? cr * l.cr : static_cast<double>(cr);
    if (l.browns) goldenBrowns418(0.5 * static_cast<double>(yy0 + yy1), cbModern, crModern, cbModern, crModern);
    if (l.oranges) oranges423(cbModern, crModern, cbModern, crModern);
    if (l.yellow > 0.0) yellowLift468(l.yellow, l.reach, static_cast<double>(yy0), static_cast<double>(yy1), cbModern, crModern, cbModern, crModern);
    rgb[0] = roundU8(yy0 + 1.402 * crModern);
    rgb[1] = roundU8(yy0 - .344136 * cbModern - .714136 * crModern);
    rgb[2] = roundU8(yy0 + 1.772 * cbModern);
    rgb[3] = roundU8(yy1 + 1.402 * crModern);
    rgb[4] = roundU8(yy1 - .344136 * cbModern - .714136 * crModern);
    rgb[5] = roundU8(yy1 + 1.772 * cbModern);
}

static void everyChroma(bool quick) {
    for (const Look& l : {Look{0, true, true, 0, 1, 1}, {0, true, true, 0, .81, .87}, {0, false, false, 0, 1, 1}, {0, true, false, 0, .75, .84},
                          {0, false, true, .4, 1, 1}, {0, true, true, 1, .93, .95},
                          {0, true, true, 1, 1, 1, 10}, {0, true, true, .7, .93, .95, 4.1}, {0, false, false, 1, 1, 1, 10}}) {
        ColorContext c = photo(0);
        c.goldenBrowns418 = l.browns;
        c.oranges423 = l.oranges;
        c.yellowLift468 = l.yellow;
        c.yellowReach521 = l.reach;
        const auto table = chromaTableFor489(c, l.cb, l.cr);
        if (!table) { report(false, "chroma table"); continue; }
        int64_t wrong = 0, original = 0;
        const int step = quick ? 7 : 1;
        #pragma omp parallel for reduction(+:wrong,original) schedule(dynamic,2)
        for (int cr = -128; cr < 128; ++cr) for (int cb = -128; cb < 128; ++cb) {
            const uint32_t start = table->start[size_t((cr + 128) * 256 + cb + 128)];
            for (int sum = (cr + cb + 256) % step; sum <= 510; sum += step) {
                const int y0 = std::max(0, sum - 255) + (sum * 7 + cb + 128) % (std::min(sum, 255) - std::max(0, sum - 255) + 1), y1 = sum - y0;
                const int at = std::clamp(sum - ChromaTable489::kLumaFrom, 0, ChromaTable489::kLumaSteps - 1);
                const auto& e = table->entries[(start & ~ChromaTable489::kByLuma) + (start >> 31 ? size_t(at) : 0)];
                if (e.original) { ++original; continue; }
                int want[6];
                pairAsBefore(l, y0, y1, cb, cr, want);
                const int got[6] = {std::clamp(y0 + e.r, 0, 255), std::clamp(y0 + e.g, 0, 255), std::clamp(y0 + e.b, 0, 255),
                                    std::clamp(y1 + e.r, 0, 255), std::clamp(y1 + e.g, 0, 255), std::clamp(y1 + e.b, 0, 255)};
                wrong += std::memcmp(want, got, sizeof want) != 0;
            }
        }
        std::printf("chroma table browns %d oranges %d yellow %.2f from %.1f codes earlier guard %.2f/%.2f: %zu entries, %lld wrong, %lld left to the original code\n",
                    l.browns, l.oranges, l.yellow, l.reach, l.cb, l.cr, table->entries.size(), (long long) wrong, (long long) original);
        report(wrong == 0, "chroma table");
    }
}

static void blocks(bool quick) {
    const Look looks[] = {{0, true, true, 0, 1, 1}, {9, true, true, 0, .8, .9}, {10, false, false, 0, 1, 1}, {11, false, true, 0, 1, 1},
                          {12, true, false, 0, .75, .84}, {0, true, true, .6, 1, 1}, {8, true, true, 0, 1, 1}, {7, false, false, 0, 1, 1}, {5, true, true, 0, 1, 1},
                          {0, true, true, 1, 1, 1, 10}, {0, true, true, .6, .8, .9, 4.1}};
    for (const Look& l : looks) for (int scene = 0; scene < kScenes; ++scene) for (int rotation : {0, 90, 180, 270, -90, 450})
        for (auto size : {std::pair<int, int>{quick ? 131 : 1030, 37}, {97, 61}, {258, 48}, {2, 3}, {1, 5}}) {
            const int w = size.first, h = size.second, workers = 1 + pick(5), rows = 1 + pick(h);
            const auto cam = frame(w, h, Scene(scene), scene == kRandom ? 65535 : RAW_MAX);
            ColorContext plain = photo(0);
            plain.colourTrialPrepared = true;
            plain.skyChromaMode1A = l.sky;
            plain.goldenBrowns418 = l.browns;
            plain.oranges423 = l.oranges;
            plain.yellowLift468 = l.yellow;
            plain.yellowReach521 = l.reach;
            ColorContext quickly = plain;
            quickly.chromaTable489 = chromaTableFor489(plain, l.cb, l.cr);
            const bool expected = l.sky == 0 || l.sky >= 9;
            report(colourRunsApply489(quickly, 1., l.cb, l.cr) == expected && !colourRunsApply489(plain, 1., l.cb, l.cr)
                   && !colourRunsApply489(quickly, 1.1, l.cb, l.cr) && !colourRunsApply489(quickly, 1., .5, l.cr), "when runs apply");
            ColorContext later = quickly;   // the table must not outlive the reach it was made for
            later.yellowReach521 += 1;
            report(!colourRunsApply489(later, 1., l.cb, l.cr), "a table for another reach");
            const bool sideways = ((rotation % 180) + 180) % 180 == 90;
            const uint32_t stride = uint32_t(sideways ? h : w) * 4u + 12u;
            std::vector<uint8_t> a(size_t(stride) * size_t(sideways ? w : h), 0xA5), b = a;
            int64_t sa[3] = {}, sb[3] = {};
            for (int y0 = 0; y0 < h; y0 += rows) {
                const int n = std::min(rows, h - y0);
                const auto* from = reinterpret_cast<const jshort*>(cam.data()) + size_t(y0) * w * 3;
                std::vector<jint> argb(size_t(n) * w);
                int64_t s[3];
                renderStripScalar(plain, from, n * w, w, argb.data(), 1., l.cb, l.cr, s);
                for (int k = 0; k < 3; ++k) sa[k] += s[k];
                writeCompletedSubrangeToBitmap(argb.data(), a.data(), stride, n, w, y0, h, 0, n, rotation);
                std::fill(argb.begin(), argb.end(), 0);
                std::atomic<int> row{0};
                std::vector<std::array<int64_t, 5>> t(size_t(workers), std::array<int64_t, 5>{});
                std::vector<std::thread> threads;
                for (int k = 0; k < workers; ++k) threads.emplace_back([&, k] {
                    colourRenderClaimedRows477(quickly, from, n, w, argb.data(), b.data(), stride, y0, h, 1., l.cb, l.cr, rotation, row,
                                               t[size_t(k)].data(), t[size_t(k)][3], t[size_t(k)][4]);
                });
                for (auto& thread : threads) thread.join();
                for (const auto& s1 : t) for (int k = 0; k < 3; ++k) sb[k] += s1[size_t(k)];
            }
            report(a == b && std::equal(sa, sa + 3, sb), "colour block");
        }
}

// ---- RAW scaling: normalizeRangeNative
static void normalisation(bool quick) {
    for (int white : {2, 1023, 4095, 16383, 65535}) for (int kind = 0; kind < 4; ++kind) {
        const int w = quick ? 131 : 1027, h = 99;
        std::array<float, 4> black = {64.f, 64.f, 64.f, 64.f};
        if (kind == 1) black = {0.f, .3f, float(white) - .5f, float(white) + 4.f};
        if (kind == 2) for (float& v : black) v = float(unit() * white * .3);
        std::vector<uint8_t> raw(size_t(w) * h * 2);
        for (size_t i = 0; i < raw.size(); i += 2) {
            const int v = kind == 3 ? pick(65536) : std::min(65535, pick(white + white / 8 + 2));
            raw[i] = uint8_t(v);
            raw[i + 1] = uint8_t(v >> 8);
        }
        std::vector<jshort> a(size_t(w) * h), b(a.size());
        std::vector<uint64_t> ha(size_t(4) * white), hb(ha.size());
        uint64_t ca = 0, cb = 0;
        normalizeRangeNative(raw.data(), a.data(), w, 0, h, black, white, ha.data(), &ca);
        std::vector<uint16_t> table;
        normalizeTable489(black, white, table);
        std::vector<std::vector<uint64_t>> bins(3, std::vector<uint64_t>(ha.size()));
        uint64_t clipped[3] = {};
        std::atomic<int> row{0};
        std::vector<std::thread> threads;
        for (int k = 0; k < 3; ++k) threads.emplace_back([&, k] {
            normalizeClaimedRows489(raw.data(), b.data(), w, h, table.data(), white, row, bins[size_t(k)].data(), &clipped[k]);
        });
        for (auto& thread : threads) thread.join();
        for (int k = 0; k < 3; ++k) {
            cb += clipped[k];
            for (size_t i = 0; i < hb.size(); ++i) hb[i] += bins[size_t(k)][i];
        }
        report(a == b && ha == hb && ca == cb, "RAW scaling");
    }
}

// ---- demosaic: trial_variance and trial_reconstruct, and 4.88's border and GPU finisher
static void borderAsBefore(const jshort* raw, int w, int h, int cfa, double nr, double nb, uint16_t* out) {
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        if (x >= 16 && x < w - 16 && y >= 16 && y < h - 16) continue;
        uint16_t* pixel = out + 3 * (size_t(y) * w + x);
        if (cfa == 0) {
            uint16_t g = mhcNeutralGreenRggb(raw, w, h, y, x, 1. / nr, 1. / nb);
            mhcPixelNeutralRbCompleteRggb(raw, w, h, y, x, g, pixel, nr, nb, 1. / nr, 1. / nb);
        } else {
            uint16_t g = mhcNeutralGreenBayerPhase(raw, w, h, y, x, 1. / nr, 1. / nb, cfa & 1, cfa >> 1);
            mhcPixelNeutralRbCompleteBayerPhase(raw, w, h, y, x, g, pixel, nr, nb, 1. / nr, 1. / nb, cfa & 1, cfa >> 1);
        }
    }
}

static double meanAsBefore(const uint16_t* raw, const float* variance, const uint8_t* clipped, int w, int i) {
    double sum = raw[i], ws = 1.;
    for (int dy = -4; dy <= 4; dy += 2) for (int dx = -4; dx <= 4; dx += 2) {
        if (!dx && !dy) continue;
        const int j = i + dy * w + dx;
        if (clipped[j]) continue;
        double distance = 0.;
        int count = 0;
        for (int py = -2; py <= 2; py += 2) for (int px = -2; px <= 2; px += 2) {
            const int a = i + py * w + px, b = j + py * w + px;
            if (clipped[a] || clipped[b]) continue;
            const double v = double(variance[a]) + variance[b];
            if (v <= 0) continue;
            const double d = double(raw[a]) - raw[b];
            distance += d * d / v;
            count++;
        }
        if (count < 7) continue;
        const double weight = std::exp(-2. * std::max(0., distance / count - 1.));
        sum += weight * raw[j];
        ws += weight;
    }
    return sum / ws;
}

static void finishAsBefore(const uint16_t* raw, const float* variance, const uint8_t* clipped, int w, int h, const float* deltaBound,
                           int y0, int rows, uint16_t* out, double* acc) {
    for (int y = y0; y < y0 + rows; y++) for (int x = 0; x < w; x++) {
        const float* g = deltaBound + size_t(y - y0) * size_t(w) * 2;
        const int i = y * w + x;
        if (x < 6 || x >= w - 6 || y < 6 || y >= h - 6 || clipped[i] || !(variance[i] > 0)) { out[i] = raw[i]; continue; }
        acc[2]++;
        const double delta = g[2 * x], bound = g[2 * x + 1];
        const auto exactly = [&] { return uint16_t(std::llround(meanAsBefore(raw, variance, clipped, w, i))); };
        if (!std::isfinite(delta) || !std::isfinite(bound) || bound < 0 || std::fabs(delta) > 65536.) { acc[5] = 1; out[i] = exactly(); continue; }
        const double value = double(raw[i]) + delta, band = 2e-4 + bound, frac = value - std::floor(value);
        if (std::fabs(frac - .5) < band) { acc[0]++; out[i] = exactly(); }
        else {
            const double r = std::floor(value + .5);
            if (r < 0 || r > 65535) { acc[5] = 1; out[i] = exactly(); continue; }
            out[i] = uint16_t(r);
        }
        if (x % 37 == 0 && y % 41 == 0) {
            acc[1]++;
            const double err = std::fabs(value - meanAsBefore(raw, variance, clipped, w, i));
            acc[3] = std::max(acc[3], err);
            acc[4] = std::max(acc[4], err / band);
        }
    }
}

// AMaZE leaves a few samples of the outer 16 pixels unsettled (4.88 against its own reference shows
// them too, and they vary from run to run). The border step replaces all of them, and the check
// after it compares the whole frame.
static bool sameInside(const std::vector<uint16_t>& a, const std::vector<uint16_t>& b, int w, int h) {
    for (int y = 16; y < h - 16; ++y) {
        const size_t from = (size_t(y) * w + 16) * 3, to = (size_t(y) * w + w - 16) * 3;
        if (!std::equal(a.begin() + long(from), a.begin() + long(to), b.begin() + long(from))) return false;
    }
    return true;
}

static void demosaic(bool quick) {
    for (int round = 0; round < (quick ? 8 : 24); ++round) {
        const int w = round % 3 == 0 ? 64 : 64 + pick(quick ? 80 : 700), h = round % 4 == 0 ? 64 : 64 + pick(quick ? 60 : 500), cfa = round % 4;
        const size_t count = size_t(w) * h;
        const auto rgb = frame(w, h, Scene(round % kScenes), 65535);
        std::vector<uint16_t> raw(count), sensor(count);
        for (size_t i = 0; i < count; ++i) { raw[i] = rgb[3 * i + pick(3)]; sensor[i] = uint16_t(raw[i] / 16); }
        const auto map = round % 5 == 0 ? std::pair<int, int>{1, 1} : round % 5 == 1 ? std::pair<int, int>{256, 256} : std::pair<int, int>{2 + pick(20), 2 + pick(16)};
        std::vector<double> gains(size_t(map.first) * map.second * 4);
        double scale = 0;
        for (double& g : gains) scale = std::max(scale, g = 1 + unit());
        const float black[4] = {64.f, 64.25f, 63.5f, 0.f};
        const double profile[6] = {.00135, 6.7e-6, 0, 0, .00137, 6.8e-6};
        // The app no longer clears these planes first, so start from junk: every entry must be written.
        std::vector<float> va(count), vb(count, -7.f);
        std::vector<uint8_t> ca(count), cb(count, 99);
        report(!trial_variance(sensor.data(), w, h, cfa, round & 1, black, 4000, profile, gains.data(), map.first, map.second, scale, va.data(), ca.data())
               && !trial_variance_parallel(sensor.data(), w, h, cfa, round & 1, black, 4000, profile, gains.data(), map.first, map.second, scale, vb.data(), cb.data(), 1 + pick(4))
               && !std::memcmp(va.data(), vb.data(), count * sizeof(float)) && ca == cb, "noise estimate");
        const double nr = .3 + unit(), nb = .3 + unit();
        std::vector<uint16_t> a(count * 3), b(count * 3, 0xA5A5);
        double sa[4], sb[4], perf[5];
        const bool noise = round & 1;
        report(!trial_reconstruct(raw.data(), noise ? va.data() : nullptr, noise ? ca.data() : nullptr, w, h, cfa, nr, nb, scale, a.data(), 2, sa)
               && !trial_reconstruct_perf(raw.data(), noise ? va.data() : nullptr, noise ? ca.data() : nullptr, w, h, cfa, nr, nb, scale, b.data(), 2, sb, perf)
               && sameInside(a, b, w, h) && std::equal(sa, sa + 4, sb), "demosaic");
        borderAsBefore(reinterpret_cast<const jshort*>(raw.data()), w, h, cfa, nr, nb, a.data());
        trialBorder(reinterpret_cast<const jshort*>(raw.data()), w, h, cfa, nr, nb, b.data(), 1 + pick(4));
        report(a == b, "border");

        // What the GPU might hand back, including what it never should.
        for (int kind = 0; kind < 3; ++kind) {
            std::vector<float> g(count * 2);
            for (size_t i = 0; i < count; ++i) {
                if (kind == 2 && pick(40) == 0) { ca[i] ^= 1; va[i] = 0; }
                g[2 * i] = float((unit() - .5) * (kind ? 9 : .4));
                g[2 * i + 1] = float(unit() * .02);
                if (kind == 1 && pick(7) == 0) g[2 * i] = float(pick(5) - 2) + .5f;     // on a rounding boundary
                if (kind == 2 && pick(50) == 0) g[2 * i] = float(std::array<double, 6>{NAN, INFINITY, -INFINITY, 7e4, -7e4, 65535.9}[size_t(pick(6))]);
                if (kind == 2 && pick(50) == 0) g[2 * i + 1] = float(std::array<double, 5>{NAN, INFINITY, -1., .49, 1e30}[size_t(pick(5))]);
            }
            std::vector<uint16_t> fa(count, 1), fb(count, 2);
            double xa[6] = {}, xb[6] = {};
            for (int y0 = 0; y0 < h; y0 += 50) {
                const int rows = std::min(50, h - y0);
                finishAsBefore(raw.data(), va.data(), ca.data(), w, h, g.data() + size_t(y0) * w * 2, y0, rows, fa.data(), xa);
                phase_noise_gpu476_finalize(raw.data(), va.data(), ca.data(), w, h, g.data() + size_t(y0) * w * 2, y0, rows, fb.data(), 3, xb);
            }
            report(fa == fb && !std::memcmp(xa, xb, sizeof xa), "GPU noise finish");
        }
    }
}

int main(int argc, char** argv) {
    bool quick = false;
    const char* only = "";
    for (int i = 1; i < argc; ++i) {
        if (!std::strcmp(argv[i], "--quick")) quick = true;
        else only = argv[i];
    }
    const auto wanted = [&](const char* step) { return !*only || !std::strcmp(only, step); };
    if (wanted("preparation")) preparation(quick);
    if (wanted("chroma")) everyChroma(quick);
    if (wanted("blocks")) blocks(quick);
    if (wanted("scaling")) normalisation(quick);
    if (wanted("demosaic")) demosaic(quick);
    std::printf("%s: %d cases, %d different\n", *only ? only : "all steps", cases, failures);
    if (wanted("preparation")) std::printf("chroma-step tie combinations in the range walked: %lld\n", (long long) tiesSeen);
    std::puts(failures || !cases ? "FAILED" : "ALL_EXACT");
    return failures || !cases;
}
