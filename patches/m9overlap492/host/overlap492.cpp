// M9OVERLAP492 exactness check, part 2: the noise filter and AMaZE at the same time.
// Usage: overlap492 [--rounds N] [--seed N]      a stand-in for the GPU, with random delays and failures
//        overlap492 --time W H MS                old and new order with a GPU that needs MS per strip
// Built with -DREAL_GPU it uses the OpenGL ES filter itself (Mesa's software GPU on a computer).
// The reference is the route 4.91 took: the variance of the whole photo, the processor's filter,
// then trial_reconstruct_perf_release476 band by band.
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <memory>
#include <thread>
#include <vector>
#include <omp.h>

struct GpuStrips492 {
    void* context;
    int (*planes)(void*, int, int, int, const float**, const uint8_t**);
    int (*finish)(void*, int, int, int, const float*, double*);
};
extern "C" {
int trial_variance_parallel(const uint16_t*, int, int, int, int, const float*, int, const double*, const double*, int, int, double,
                            float*, uint8_t*, int);
int trial_reconstruct_perf_release476(const uint16_t*, const float*, const uint8_t*, int, int, int, double, double, double, uint16_t*,
        int, double*, double*, void (*)(void*), void*,
        int (*)(const uint16_t*, const float*, const uint8_t*, int, int, uint16_t*, int, void*), void*);
int trial_reconstruct_overlap492(const uint16_t*, const uint16_t*, int, int, int, int, const float*, int, const double*, const double*,
        int, int, double, double, double, uint16_t*, int, double*, double*, double*);
int phase_noise_gpu476_finalize(const uint16_t*, const float*, const uint8_t*, int, int, const float*, int, int, uint16_t*, int, double*);
int phase_noise_symtile_adaptive_exact(const uint16_t*, const float*, const uint8_t*, int, int, uint16_t*, int);
}

using Clock = std::chrono::steady_clock;
static double msSince(Clock::time_point t) { return std::chrono::duration<double, std::milli>(Clock::now() - t).count(); }
static uint64_t state = 492;
static uint64_t next() { state ^= state << 13; state ^= state >> 7; state ^= state << 17; return state; }
static double unit() { return double(next() >> 11) * 0x1p-53; }
static int pick(int n) { return int(next() % uint64_t(n)); }

#ifndef REAL_GPU
// The filter's weighted mean for one pixel, from phase_noise(); planes start at row `top`.
static double mean(const uint16_t* raw, const float* variance, const uint8_t* cut, int w, int top, int y, int x) {
    const auto at = [&](int yy, int xx) { return size_t(yy) * w + xx; };
    const auto in = [&](int yy, int xx) { return size_t(yy - top) * w + xx; };
    double sum = raw[at(y, x)], weights = 1;
    for (int dy = -4; dy <= 4; dy += 2) for (int dx = -4; dx <= 4; dx += 2) {
        if ((!dy && !dx) || cut[in(y + dy, x + dx)]) continue;
        double distance = 0; int count = 0;
        for (int py = -2; py <= 2; py += 2) for (int px = -2; px <= 2; px += 2) {
            if (cut[in(y + py, x + px)] || cut[in(y + dy + py, x + dx + px)]) continue;
            const double v = double(variance[in(y + py, x + px)]) + variance[in(y + dy + py, x + dx + px)];
            if (!(v > 0)) continue;
            const double d = double(raw[at(y + py, x + px)]) - raw[at(y + dy + py, x + dx + px)];
            distance += d * d / v; ++count;
        }
        if (count < 7) continue;
        const double weight = std::exp(-2. * std::max(0., distance / count - 1.));
        sum += weight * raw[at(y + dy, x + dx)]; weights += weight;
    }
    return sum / weights;
}
static struct { int stripRows = 64, failAt = -1, spoilAt = -1, delayUs = 0; double stripMs = 0; const std::vector<float>* ready = nullptr;
                bool worst = false; } gpu;
static void answer(const uint16_t* raw, const float* variance, const uint8_t* cut, int w, int h, int top, int y, float* out) {
    for (int x = 0; x < w; ++x) {
        out[2 * x] = out[2 * x + 1] = 0;
        if (x < 6 || x >= w - 6 || y < 6 || y >= h - 6 || cut[size_t(y - top) * w + x] || !(variance[size_t(y - top) * w + x] > 0)) continue;
        out[2 * x] = float(mean(raw, variance, cut, w, top, y, x) - raw[size_t(y) * w + x]);
        out[2 * x + 1] = gpu.worst ? .02f : 1e-5f + std::fabs(out[2 * x]) * 1e-6f;
    }
}
extern "C" int phase_noise_gpu492(const uint16_t* raw, int w, int h, const GpuStrips492* strips, double* g) {
    std::fill(g, g + 20, 0.);
    const int rows = gpu.stripRows, count = (h + rows - 1) / rows;
    std::vector<float> held[2];
    Clock::time_point due[2];
    double acc[6] = {};
    const auto finish = [&](int strip) {
        const int y0 = strip * rows, n = std::min(rows, h - y0);
        if (gpu.stripMs > 0) std::this_thread::sleep_until(due[strip & 1]);
        if (gpu.delayUs) std::this_thread::sleep_for(std::chrono::microseconds(pick(gpu.delayUs)));
        const float* values = gpu.ready ? gpu.ready->data() + size_t(y0) * w * 2 : held[strip & 1].data();
        return strips->finish(strips->context, strip, y0, n, values, acc) == 0;
    };
    for (int strip = 0; strip < count; ++strip) {
        if (strip == gpu.failAt) return int(g[0] = -7);
        const int y0 = strip * rows, n = std::min(rows, h - y0), top = std::max(0, y0 - 6), end = std::min(h, y0 + n + 6);
        const float* variance = nullptr; const uint8_t* cut = nullptr;
        if (strips->planes(strips->context, strip, top, end, &variance, &cut)) return int(g[0] = -7);
        if (gpu.ready) {
            // The GPU takes strips one after another; upload costs this thread a quarter of the time.
            std::this_thread::sleep_for(std::chrono::microseconds(int(gpu.stripMs * 250)));
            due[strip & 1] = std::max(Clock::now(), strip ? due[(strip + 1) & 1] : Clock::now())
                    + std::chrono::microseconds(int(gpu.stripMs * 1000));
        } else {
            held[strip & 1].resize(size_t(n) * w * 2);
            for (int y = y0; y < y0 + n; ++y) answer(raw, variance, cut, w, h, top, y, held[strip & 1].data() + size_t(y - y0) * w * 2);
            if (strip == gpu.spoilAt) held[strip & 1][size_t(pick(n)) * w * 2 + size_t(6 + pick(w - 12)) * 2] = std::numeric_limits<float>::quiet_NaN();
        }
        if (strip > 0 && !finish(strip - 1)) return int(g[0] = -7);
    }
    if (!finish(count - 1)) return int(g[0] = -7);
    g[0] = 1; g[6] = acc[0]; g[7] = acc[1]; g[12] = acc[2]; g[8] = acc[3]; g[9] = acc[4]; g[19] = 1;
    return 0;
}
#endif

struct Shot {
    int w, h, cfa, originY, mw, mh, white;
    float black[4]; double profile[6], scale, nr, nb;
    std::vector<double> gains;
    std::vector<uint16_t> sensor, raw;
};
static Shot shot(int w, int h, int kind) {
    Shot s;
    s.w = w; s.h = h; s.cfa = pick(4); s.originY = pick(2); s.mw = 1 + pick(24); s.mh = 1 + pick(18); s.white = 1023 + pick(15000);
    for (float& b : s.black) b = float(pick(2) ? 64 : 60 + 8 * unit());
    for (int i = 0; i < 6; ++i) s.profile[i] = (i & 1 ? 1e-6 : 3e-4) * (.2 + unit());
    s.scale = 1;
    s.gains.resize(size_t(s.mw) * s.mh * 4);
    for (double& g : s.gains) { g = 1 + 2 * unit() * unit(); s.scale = std::max(s.scale, g); }
    s.nr = .35 + .9 * unit(); s.nb = .3 + .9 * unit();
    s.sensor.resize(size_t(w) * h); s.raw.resize(s.sensor.size());
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        double v = kind == 0 ? unit() : .02 + .5 * (.5 + .5 * std::sin(x * .05 + y * .031)) * (((x / 37 + y / 23) & 3) ? .4 : 1) + .02 * (unit() - .5);
        if (kind == 2 && pick(40) == 0) v = 1.2;
        if (kind == 3) v = pick(2) ? 0 : 1;
        const double b = s.black[(y & 1) * 2 + (x & 1)], span = s.white - b;
        const size_t i = size_t(y) * w + x;
        s.sensor[i] = uint16_t(std::min(double(s.white), std::max(0., b + v * span)));
        s.raw[i] = uint16_t(std::min(65535., std::max(0., (s.sensor[i] - b) / span) * 65535. * (.4 + .5 * x / w)));
    }
    return s;
}
static int before(const Shot& s, std::vector<uint16_t>& out, double* stats, int workers) {
    const size_t n = s.raw.size();
    std::unique_ptr<float[]> variance(new float[n]); std::unique_ptr<uint8_t[]> cut(new uint8_t[n]);
    if (trial_variance_parallel(s.sensor.data(), s.w, s.h, s.cfa, s.originY, s.black, s.white, s.profile, s.gains.data(), s.mw, s.mh,
                                s.scale, variance.get(), cut.get(), workers)) return -99;
    double perf[5];
    return trial_reconstruct_perf_release476(s.raw.data(), variance.get(), cut.get(), s.w, s.h, s.cfa, s.nr, s.nb, s.scale, out.data(),
            workers, stats, perf, nullptr, nullptr, nullptr, nullptr);
}

int main(int argc, char** argv) {
    int rounds = 24, reference = 4, timeW = 0, timeH = 0; double stripMs = 0;
    for (int i = 1; i < argc; ++i) {
        if (!std::strcmp(argv[i], "--rounds")) rounds = std::atoi(argv[++i]);
        else if (!std::strcmp(argv[i], "--seed")) state = 492 + 7919ull * std::strtoull(argv[++i], nullptr, 10);
        else if (!std::strcmp(argv[i], "--reference-workers")) reference = std::atoi(argv[++i]);
        else if (!std::strcmp(argv[i], "--time") && i + 3 < argc) { timeW = std::atoi(argv[++i]); timeH = std::atoi(argv[++i]); stripMs = std::atof(argv[++i]); }
    }
#ifndef REAL_GPU
    if (timeW) {
        const Shot s = shot(timeW, timeH, 1);
        const int workers = int(std::thread::hardware_concurrency());
        const size_t n = s.raw.size();
        std::unique_ptr<float[]> variance(new float[n]); std::unique_ptr<uint8_t[]> cut(new uint8_t[n]);
        trial_variance_parallel(s.sensor.data(), s.w, s.h, s.cfa, s.originY, s.black, s.white, s.profile, s.gains.data(), s.mw, s.mh, s.scale,
                                variance.get(), cut.get(), workers);
        std::vector<float> ready(n * 2);
        #pragma omp parallel for schedule(dynamic, 8)
        for (int y = 0; y < s.h; ++y) answer(s.raw.data(), variance.get(), cut.get(), s.w, s.h, 0, y, ready.data() + size_t(y) * s.w * 2);
        gpu.ready = &ready; gpu.stripMs = stripMs; gpu.stripRows = std::max(16, ((1 << 21) / s.w) & ~15);
        std::vector<uint16_t> a(n * 3), b(n * 3);
        for (int round = 0; round < 3; ++round) {
            double stats[4], perf[8], old[5], g[20];
            auto t = Clock::now();
            std::unique_ptr<float[]> v2(new float[n]); std::unique_ptr<uint8_t[]> c2(new uint8_t[n]);
            trial_variance_parallel(s.sensor.data(), s.w, s.h, s.cfa, s.originY, s.black, s.white, s.profile, s.gains.data(), s.mw, s.mh, s.scale,
                                    v2.get(), c2.get(), workers);
            const double varianceMs = msSince(t);
            struct In { const float* v; const uint8_t* c; int workers; } in{v2.get(), c2.get(), workers};
            trial_reconstruct_perf_release476(s.raw.data(), v2.get(), c2.get(), s.w, s.h, s.cfa, s.nr, s.nb, s.scale, a.data(), workers, stats, old,
                    nullptr, nullptr, [](const uint16_t* r, const float* v, const uint8_t* c, int w, int h, uint16_t* o, int n, void*) {
                        struct Whole { const uint16_t* r; const float* v; const uint8_t* c; int w, h; uint16_t* o; int n; } whole{r, v, c, w, h, o, n};
                        const GpuStrips492 strips{&whole,
                            [](void* p, int, int top, int, const float** a, const uint8_t** b) {
                                auto* f = static_cast<Whole*>(p); *a = f->v + size_t(top) * f->w; *b = f->c + size_t(top) * f->w; return 0; },
                            [](void* p, int, int y0, int rows, const float* d, double* acc) {
                                auto* f = static_cast<Whole*>(p);
                                return phase_noise_gpu476_finalize(f->r, f->v, f->c, f->w, f->h, d, y0, rows, f->o, f->n, acc); }};
                        double g[20];
                        return phase_noise_gpu492(r, w, h, &strips, g);
                    }, &in);
            const double oldMs = msSince(t);
            t = Clock::now();
            const int rc = trial_reconstruct_overlap492(s.raw.data(), s.sensor.data(), s.w, s.h, s.cfa, s.originY, s.black, s.white, s.profile,
                    s.gains.data(), s.mw, s.mh, s.scale, s.nr, s.nb, b.data(), workers, stats, perf, g);
            std::printf("before %.0f ms (variance %.0f, filter %.0f, blend %.0f, input %.0f, AMaZE %.0f, rounding %.0f)   overlapped %.0f ms"
                        " (filter done at %.0f; thread ms: variance %.0f, finish %.0f, input %.0f, AMaZE %.0f, rounding %.0f)  %s\n",
                    oldMs, varianceMs, old[0], old[1], old[2], old[3], old[4], msSince(t), perf[0], perf[2], perf[3], perf[4], perf[5], perf[6],
                    rc || a != b ? "DIFFERENT" : "same");
        }
        return 0;
    }
#endif
    int bad = 0, done = 0, declined = 0;
    for (int round = 0; round < rounds; ++round) {
        const bool phone = round % 3 == 0;
        const int w = phone ? 128 * (1 + pick(9)) : 64 + 2 * pick(round % 5 == 0 ? 40 : 550), h = phone ? 128 * (1 + pick(5)) : 64 + 2 * pick(round % 5 == 1 ? 40 : 300), workers = 1 + pick(8);
        const Shot s = shot(w, h, round % 4);
        std::vector<uint16_t> a(s.raw.size() * 3), b(a.size(), 0xABCD);
        double was[4], is[4], perf[8], g[20];
        bool expected = true;
#ifndef REAL_GPU
        gpu.stripRows = 16 * (1 + pick(20)); gpu.delayUs = pick(3) ? 0 : 3000; gpu.worst = pick(6) == 0;
        const int strips = (h + gpu.stripRows - 1) / gpu.stripRows;
        gpu.failAt = round % 8 == 6 ? pick(strips) : -1; gpu.spoilAt = round % 8 == 7 ? pick(strips) : -1;
        expected = gpu.failAt < 0;
#endif
        const int rcOld = before(s, a, was, reference);
        const int rc = trial_reconstruct_overlap492(s.raw.data(), s.sensor.data(), w, h, s.cfa, s.originY, s.black, s.white, s.profile,
                s.gains.data(), s.mw, s.mh, s.scale, s.nr, s.nb, b.data(), workers, is, perf, g);
        if (rc) {
            ++declined;
#ifndef REAL_GPU
            if (expected && gpu.spoilAt < 0) { ++bad; std::printf("declined round %d (%d x %d): %d, gpu %g\n", round, w, h, rc, g[0]); }
#else
            ++bad; std::printf("declined round %d (%d x %d): %d, gpu %g\n", round, w, h, rc, g[0]);
#endif
            continue;
        }
        ++done;
        if (rcOld || a != b || std::memcmp(was, is, sizeof was) || !expected) {
            ++bad;
            size_t differ = 0;
            for (size_t i = 0; i < a.size(); ++i) differ += a[i] != b[i];
            std::printf("DIFFERENT round %d: %d x %d cfa %d, %zu samples, stats %g %g %g / %g %g %g\n", round, w, h, s.cfa, differ,
                        was[1], was[2], was[3], is[1], is[2], is[3]);
            size_t inside = 0;
            for (int y = 16; y < h - 16; ++y) for (int x = 16; x < w - 16; ++x) for (int c = 0; c < 3; ++c) {
                const size_t i = (size_t(y) * w + x) * 3 + c;
                if (a[i] != b[i] && ++inside <= 6) std::printf("   row %d column %d channel %d: %d, now %d\n", y, x, c, a[i], b[i]);
            }
            std::vector<uint16_t> c(a.size());
            size_t again = 0;
            for (int k = 0; k < 6; ++k) { before(s, c, was, 1 + k); again += a != c; }
            std::printf("   %zu inside the 16-pixel border; the old route differs from itself in %zu of 6 repeats\n", inside, again);
        }
    }
    std::printf("M9OVERLAP492: %d photos compared, %d different; %d more handed back to the old route, as they should be\n", done, bad, declined);
    return bad ? 1 : 0;
}
