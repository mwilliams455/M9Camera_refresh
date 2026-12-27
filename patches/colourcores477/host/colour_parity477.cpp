// COLOURCORES477 parity: the 4.77 M9 colour block render must write every bitmap byte and every
// statistic exactly as 4.76 did. The reference below is 4.76's worker loop, copied from
// renderBlockParallelDirectBitmap: equal row slices per worker, renderStripScalar, then
// writeCompletedSubrangeToBitmap. The candidate is 4.77's colourRenderClaimedRows477, run on
// the same number of threads. Synthetic frames only. Exit code 0 only when every case matches.
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <random>
#include <thread>
#include <vector>
#include "m9color_jni.cpp"

namespace {

using Clock = std::chrono::steady_clock;

struct Variant {
    const char* name;
    int sky;
    bool prepared;
    bool browns;
    bool oranges;
    double yellow;
};

const Variant kVariants[] = {
    {"plain", 0, false, false, false, 0.0},
    {"sky8", 8, false, false, false, 0.0},
    {"sky9_prepared", 9, true, false, false, 0.0},
    {"sky10_prepared", 10, true, false, false, 0.0},
    {"shipped_look", 9, true, true, true, 0.35},
    {"browns_only", 0, false, true, false, 0.0},
    {"oranges_yellow", 0, false, false, true, 0.35},
};

ColorContext makeContext(const Variant& v) {
    ColorContext q;
    q.cw = {1.04, 1.0, 0.97};
    const double a[9] = {1.12, -0.08, -0.04, -0.06, 1.10, -0.04, -0.02, -0.10, 1.12};
    const double b[9] = {0.95, 0.04, 0.01, 0.03, 0.99, -0.02, 0.00, 0.06, 0.94};
    std::copy(a, a + 9, q.camToPp.begin());
    std::copy(b, b + 9, q.ppToM9.begin());
    std::copy(a, a + 9, q.adapt50To65.begin());
    std::copy(b, b + 9, q.ppToXyz.begin());
    std::copy(a, a + 9, q.xyz2Srgb.begin());
    q.hueDivisions = 6;
    q.satDivisions = 3;
    q.hsm.resize(static_cast<size_t>(q.hueDivisions * q.satDivisions * 3));
    for (size_t i = 0; i < q.hsm.size(); i += 3) {
        q.hsm[i] = std::sin(0.7 * static_cast<double>(i)) * 4.0;
        q.hsm[i + 1] = 1.0 + 0.05 * std::cos(0.3 * static_cast<double>(i));
        q.hsm[i + 2] = 1.0 - 0.03 * std::sin(0.5 * static_cast<double>(i));
    }
    for (int i = 0; i < 2048; ++i) {
        q.curve[static_cast<size_t>(i)] = static_cast<uint8_t>(
                std::min(255, static_cast<int>(255.0 * std::pow(i / 2047.0, 1.0 / 2.2) + 0.5)));
    }
    q.skyChromaMode1A = v.sky;
    q.colourTrialPrepared = v.prepared;
    q.goldenBrowns418 = v.browns;
    q.oranges423 = v.oranges;
    q.yellowLift468 = v.yellow;
    q.yellowReach521 = 10 * v.yellow;   // M9PHONECOLOUR521
    return q;
}

// Smooth gradients, hard edges, a near-white sky patch, saturated and clipped pixels, noise.
std::vector<jshort> makeFrame(int w, int h, uint32_t seed) {
    std::vector<jshort> cam(static_cast<size_t>(w) * h * 3u);
    std::mt19937 rng(seed);
    std::normal_distribution<double> noise(0.0, 1.0);
    std::uniform_int_distribution<int> any(0, 65535);
    for (int y = 0; y < h; ++y) {
        for (int x = 0; x < w; ++x) {
            const double u = static_cast<double>(x) / w;
            const double v = static_cast<double>(y) / h;
            double base = 0.06 + 0.55 * v + 0.15 * std::sin(17.0 * u) + (((x / 37) + (y / 29)) % 3 == 0 ? 0.22 : 0.0);
            if (u > 0.7 && v < 0.25) base = 0.97;
            double c[3] = {base * (0.7 + 0.5 * u), base * (0.9 + 0.2 * std::sin(5.0 * v)), base * (1.25 - 0.5 * v)};
            if (((x * 7 + y * 3) % 101) == 0) { c[0] = 1.1; c[1] = 0.2; c[2] = 0.05; }
            for (int k = 0; k < 3; ++k) {
                int value = static_cast<int>(std::lround(c[k] * RAW_MAX + noise(rng) * 60.0));
                if (((x + 13 * y + k) % 997) == 0) value = any(rng);
                value = std::max(0, std::min(65535, value));
                cam[3u * (static_cast<size_t>(y) * w + x) + static_cast<size_t>(k)] = static_cast<jshort>(static_cast<uint16_t>(value));
            }
        }
    }
    return cam;
}

struct Output {
    std::vector<uint8_t> bitmap;
    std::array<int64_t, 3> stats{};
    double wallMs = 0.0;
};

void bitmapShape(int w, int h, int rotation, uint32_t pad, uint32_t& stride, int& bitmapHeight) {
    const int r = ((rotation % 360) + 360) % 360;
    const bool sideways = r == 90 || r == 270;
    stride = static_cast<uint32_t>(sideways ? h : w) * 4u + pad;
    bitmapHeight = sideways ? w : h;
}

// 4.76 renderBlockParallelDirectBitmap worker loop, block by block.
Output reference476(const ColorContext& ctx, const std::vector<jshort>& cam, int w, int h, int blockRows,
                    int workers, int rotation, uint32_t pad) {
    Output out;
    uint32_t stride; int bitmapHeight;
    bitmapShape(w, h, rotation, pad, stride, bitmapHeight);
    out.bitmap.assign(static_cast<size_t>(stride) * bitmapHeight, 0xA5);
    const auto started = Clock::now();
    for (int blockY0 = 0; blockY0 < h; blockY0 += blockRows) {
        const int rows = std::min(blockRows, h - blockY0);
        const jshort* camBase = cam.data() + static_cast<size_t>(blockY0) * w * 3u;
        std::vector<jint> argb(static_cast<size_t>(rows) * w);
        const int workerCount = std::max(1, std::min(workers, rows));
        std::vector<std::array<int64_t, 3>> workerStats(static_cast<size_t>(workerCount));
        std::vector<std::thread> threads;
        for (int worker = 0; worker < workerCount; ++worker) {
            const int y0 = (rows * worker) / workerCount;
            const int y1 = (rows * (worker + 1)) / workerCount;
            threads.emplace_back([&, worker, y0, y1]() {
                const size_t pixelOffset = static_cast<size_t>(y0) * static_cast<size_t>(w);
                renderStripScalar(ctx, camBase + pixelOffset * 3u, (y1 - y0) * w, w, argb.data() + pixelOffset,
                                  1.0, 1.0, 1.0, workerStats[static_cast<size_t>(worker)].data());
                writeCompletedSubrangeToBitmap(argb.data(), out.bitmap.data(), stride, rows, w, blockY0, h,
                                               y0, y1, rotation);
            });
        }
        for (auto& t : threads) t.join();
        for (const auto& s : workerStats) for (int k = 0; k < 3; ++k) out.stats[static_cast<size_t>(k)] += s[static_cast<size_t>(k)];
    }
    out.wallMs = std::chrono::duration<double, std::milli>(Clock::now() - started).count();
    return out;
}

// 4.77: the same blocks and thread count, rows claimed by colourRenderClaimedRows477.
Output candidate477(const ColorContext& ctx, const std::vector<jshort>& cam, int w, int h, int blockRows,
                    int workers, int rotation, uint32_t pad) {
    Output out;
    uint32_t stride; int bitmapHeight;
    bitmapShape(w, h, rotation, pad, stride, bitmapHeight);
    out.bitmap.assign(static_cast<size_t>(stride) * bitmapHeight, 0xA5);
    const auto started = Clock::now();
    for (int blockY0 = 0; blockY0 < h; blockY0 += blockRows) {
        const int rows = std::min(blockRows, h - blockY0);
        const jshort* camBase = cam.data() + static_cast<size_t>(blockY0) * w * 3u;
        std::vector<jint> argb(static_cast<size_t>(rows) * w);
        const int workerCount = std::max(1, std::min(workers, rows));
        std::vector<std::array<int64_t, 3>> workerStats(static_cast<size_t>(workerCount));
        std::vector<int64_t> renderNs(static_cast<size_t>(workerCount), 0), writeNs(static_cast<size_t>(workerCount), 0);
        std::atomic<int> nextRow{0};
        std::vector<std::thread> threads;
        for (int worker = 0; worker < workerCount; ++worker) {
            threads.emplace_back([&, worker]() {
                const size_t index = static_cast<size_t>(worker);
                colourRenderClaimedRows477(ctx, camBase, rows, w, argb.data(), out.bitmap.data(), stride, blockY0, h,
                                           1.0, 1.0, 1.0, rotation, nextRow, workerStats[index].data(),
                                           renderNs[index], writeNs[index]);
            });
        }
        for (auto& t : threads) t.join();
        for (const auto& s : workerStats) for (int k = 0; k < 3; ++k) out.stats[static_cast<size_t>(k)] += s[static_cast<size_t>(k)];
    }
    out.wallMs = std::chrono::duration<double, std::milli>(Clock::now() - started).count();
    return out;
}

int failures = 0;
int cases = 0;

void check(const char* label, const Variant& v, int w, int h, int blockRows, int workers, int rotation, uint32_t pad,
           bool timing) {
    const ColorContext ctx = makeContext(v);
    const auto cam = makeFrame(w, h, static_cast<uint32_t>(w * 31 + h * 7 + rotation));
    const Output ref = reference476(ctx, cam, w, h, blockRows, workers, rotation, pad);
    const Output got = candidate477(ctx, cam, w, h, blockRows, workers, rotation, pad);
    ++cases;
    size_t firstDiff = ref.bitmap.size();
    size_t diffs = 0;
    if (ref.bitmap.size() == got.bitmap.size()) {
        for (size_t i = 0; i < ref.bitmap.size(); ++i) {
            if (ref.bitmap[i] != got.bitmap[i]) { if (diffs == 0) firstDiff = i; ++diffs; }
        }
    } else {
        diffs = 1;
    }
    // Every pixel inside the image must have been written (padding bytes stay 0xA5 in both).
    size_t untouched = 0;
    {
        uint32_t stride; int bitmapHeight;
        bitmapShape(w, h, rotation, pad, stride, bitmapHeight);
        const int bitmapWidth = static_cast<int>((stride - pad) / 4u);
        for (int y = 0; y < bitmapHeight; ++y) {
            for (int x = 0; x < bitmapWidth; ++x) {
                const uint8_t* p = got.bitmap.data() + static_cast<size_t>(y) * stride + static_cast<size_t>(x) * 4u;
                if (p[0] == 0xA5 && p[1] == 0xA5 && p[2] == 0xA5 && p[3] == 0xA5) ++untouched;
            }
        }
    }
    const bool statsSame = ref.stats == got.stats;
    const bool ok = diffs == 0 && statsSame && untouched == 0;
    if (!ok) ++failures;
    std::printf("%s %-14s %-16s %5dx%-5d block %3d workers %2d rot %3d pad %2u | bytes %s stats %s (even %lld edge %lld white %lld)",
                ok ? "PASS" : "FAIL", label, v.name, w, h, blockRows, workers, rotation, pad,
                diffs == 0 ? "same" : "DIFFER", statsSame ? "same" : "DIFFER",
                static_cast<long long>(got.stats[0]), static_cast<long long>(got.stats[1]), static_cast<long long>(got.stats[2]));
    if (diffs) std::printf(" | %zu bytes differ, first at %zu", diffs, firstDiff);
    if (untouched) std::printf(" | %zu pixels never written", untouched);
    if (timing) std::printf(" | wall 4.76 %.0f ms, 4.77 %.0f ms", ref.wallMs, got.wallMs);
    std::printf("\n");
}

}  // namespace

int main(int argc, char** argv) {
    const bool full = argc > 1 && std::strcmp(argv[1], "--full") == 0;
    const int rotations[] = {0, 90, 180, 270, -90, 450};
    // Every rotation and context variant, odd and even widths, partial last blocks.
    for (const Variant& v : kVariants) {
        for (int rotation : rotations) {
            check("shape", v, 97, 61, 16, 3, rotation, 0, false);
            check("shape", v, 128, 70, 33, 8, rotation, 12, false);
        }
    }
    // Block row counts around the 16-row chunk, and worker counts from 1 to more than rows.
    const int blockRowsList[] = {1, 7, 15, 16, 17, 33, 384};
    const int workerList[] = {1, 2, 3, 8, 16};
    for (int blockRows : blockRowsList) {
        for (int workers : workerList) {
            check("blocks", kVariants[4], 211, 401, blockRows, workers, 90, 4, false);
            check("blocks", kVariants[0], 210, 113, blockRows, workers, 270, 0, false);
        }
    }
    // Phone-shaped frames: 12 MP and 50 MP, 384-row blocks, 8 workers, portrait rotation.
    check("12mp", kVariants[4], 4096, 3072, 384, 8, 90, 0, true);
    check("12mp", kVariants[4], 4096, 3072, 384, 8, 270, 0, true);
    if (full) {
        check("50mp", kVariants[4], 8192, 6144, 384, 8, 90, 0, true);
        check("50mp", kVariants[4], 8192, 6144, 384, 8, 0, 0, true);
    }
    std::printf("COLOURCORES477 %d cases, %d failed\n", cases, failures);
    return failures == 0 ? 0 : 1;
}
