// Compares m9range551.inc with a plain double-precision version of the same steps, and with itself on other numbers of
// workers. Prints one line per photo with a hash, which must be the same on every processor.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cfloat>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <thread>
#include <vector>
#if defined(__ARM_NEON)
#include <arm_neon.h>
#endif
#include STEPS
#include "m9range551.inc"

static uint64_t hash(const void* at, size_t n) {
    uint64_t h = 1469598103934665603ull;
    for (size_t i = 0; i < n; ++i) h = (h ^ static_cast<const uint8_t*>(at)[i]) * 1099511628211ull;
    return h;
}
static double sm(double a, double b, double x) { double t = std::min(1., std::max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t); }

struct Case { const char* name; int w, h; double scale, push, lift; int factor; double white[3]; int kind; };

static std::vector<uint16_t> photo(const Case& c) {
    std::vector<uint16_t> out(static_cast<size_t>(c.w) * c.h * 3);
    uint32_t state = 551;
    const auto next = [&] { state = state * 1664525u + 1013904223u; return state >> 16; };
    for (int y = 0; y < c.h; ++y) for (int x = 0; x < c.w; ++x) for (int k = 0; k < 3; ++k) {
        double v;
        if (c.kind == 1) v = next();                       // every value there is
        else if (c.kind == 2) v = 65535;                   // nothing but light
        else if (c.kind == 3) v = 0;
        else {                                             // a bright window in a dark room, with noise
            const bool window = x > c.w * 2 / 3 && y < c.h / 2;
            const double base = window ? 30000 + 45000. * x / c.w : 90 + 1500. * y / c.h * (1 + 0.5 * k);
            v = base * (1 + 0.1 * (next() / 65535. - .5)) + 20 * (next() / 65535.);
        }
        out[(static_cast<size_t>(y) * c.w + x) * 3 + k] = static_cast<uint16_t>(std::min(65535., std::max(0., v)));
    }
    return out;
}

/** The steps as the notes describe them, in doubles and with libm. */
static std::vector<double> plain(const Case& c, const std::vector<uint16_t>& in) {
    const int w = (c.w + c.factor - 1) / c.factor, h = (c.h + c.factor - 1) / c.factor, r = range551::kRadius;
    const auto light = [&](double* v) {
        double gone[3];
        for (int k = 0; k < 3; ++k) { gone[k] = std::min(1., std::max(0., (v[k] * c.scale / 65535 - .92) / .065)); v[k] = v[k] * c.scale / 65535 / c.white[k]; }
        const double r0 = v[0], b0 = v[2];
        v[0] += gone[0] * std::max(0., b0 - r0); v[2] += gone[2] * std::max(0., r0 - b0);
        v[1] += gone[1] * std::max(0., (v[0] + v[2]) / 2 - v[1]);
    };
    const auto bright = [&](const double* v) { return std::log2(std::max(1e-4, .25 * v[0] + .6 * v[1] + .15 * v[2]) * c.push); };
    std::vector<double> L(static_cast<size_t>(w) * h), m(L), q(L), a(L), b(L);
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        double v[3] = {}; int n = 0;
        for (int j = y * c.factor; j < std::min(c.h, (y + 1) * c.factor); ++j) for (int i = x * c.factor; i < std::min(c.w, (x + 1) * c.factor); ++i, ++n)
            for (int k = 0; k < 3; ++k) v[k] += in[(static_cast<size_t>(j) * c.w + i) * 3 + k];
        for (double& k : v) k /= n;
        light(v); L[static_cast<size_t>(y) * w + x] = bright(v);
    }
    const auto box = [&](const std::vector<double>& f) {
        std::vector<double> sum(static_cast<size_t>(w + 1) * (h + 1)), out(f.size());
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x)
            sum[static_cast<size_t>(y + 1) * (w + 1) + x + 1] = f[static_cast<size_t>(y) * w + x] + sum[static_cast<size_t>(y) * (w + 1) + x + 1]
                    + sum[static_cast<size_t>(y + 1) * (w + 1) + x] - sum[static_cast<size_t>(y) * (w + 1) + x];
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
            const int y0 = std::max(0, y - r), y1 = std::min(h, y + r + 1), x0 = std::max(0, x - r), x1 = std::min(w, x + r + 1);
            out[static_cast<size_t>(y) * w + x] = (sum[static_cast<size_t>(y1) * (w + 1) + x1] - sum[static_cast<size_t>(y0) * (w + 1) + x1]
                    - sum[static_cast<size_t>(y1) * (w + 1) + x0] + sum[static_cast<size_t>(y0) * (w + 1) + x0]) / ((y1 - y0) * (x1 - x0));
        }
        return out;
    };
    std::vector<double> LL(L); for (double& v : LL) v *= v;
    m = box(L); q = box(LL);
    for (size_t i = 0; i < L.size(); ++i) { const double v = std::max(0., q[i] - m[i] * m[i]); a[i] = v / (v + range551::kEdge); b[i] = m[i] - a[i] * m[i]; }
    a = box(a); b = box(b);
    const auto at = [&](const std::vector<double>& f, double x, double y) {
        x = std::min(w - 1., std::max(0., (x + .5) / c.factor - .5)); y = std::min(h - 1., std::max(0., (y + .5) / c.factor - .5));
        const int x0 = static_cast<int>(x), y0 = static_cast<int>(y), x1 = std::min(w - 1, x0 + 1), y1 = std::min(h - 1, y0 + 1);
        const double u = x - x0, v = y - y0;
        return (1 - v) * ((1 - u) * f[static_cast<size_t>(y0) * w + x0] + u * f[static_cast<size_t>(y0) * w + x1])
                + v * ((1 - u) * f[static_cast<size_t>(y1) * w + x0] + u * f[static_cast<size_t>(y1) * w + x1]);
    };
    std::vector<double> out(in.size());
    for (int y = 0; y < c.h; ++y) for (int x = 0; x < c.w; ++x) {
        double v[3];
        for (int k = 0; k < 3; ++k) v[k] = in[(static_cast<size_t>(y) * c.w + x) * 3 + k];
        light(v);
        const double B = at(a, x, y) * bright(v) + at(b, x, y);
        const double gain = c.push * std::pow(2, c.lift * (1 - sm(-5.5, -2.2, B)) * sm(-11, -8, B));
        for (int k = 0; k < 3; ++k) {
            double X = v[k] * gain;
            if (X > .5) { const double t = (X - .5) / .5, T = (2 - .5) / .5; X = .5 + .5 * t * (1 + t / (T * T)) / (1 + t); }
            out[(static_cast<size_t>(y) * c.w + x) * 3 + k] = std::min(1., X) * c.white[k] * 65535;
        }
    }
    return out;
}

int main(int argc, char** argv) {
    const Case cases[] = {
        {"room", 1031, 771, 1.31, 1.0, .5, 4, {.52, 1, .61}, 0}, {"room_push", 1031, 771, 1.31, 2.0, 1, 4, {.52, 1, .61}, 0},
        {"room_cells8", 1999, 1203, 1.07, 3.2, .26, 8, {.47, 1, .33}, 0}, {"noise", 700, 501, 1.0, 1.7, 1, 3, {1, .8, .7}, 1},
        {"light", 320, 200, 1.4, 1.0, 1, 1, {.6, 1, .5}, 2}, {"black", 320, 200, 1.4, 4.0, 1, 2, {.6, 1, .5}, 3},
        {"no_lift", 640, 480, 1.0, 1.0, 0, 4, {.6, 1, .5}, 0}, {"small", 37, 21, 1.1, 1.0, 1, 4, {.6, 1, .5}, 0}, {"two", 2, 2, 1.1, 1.0, 1, 4, {.6, 1, .5}, 0}};
    bool good = true;
    for (const Case& c : cases) {
        const std::vector<uint16_t> in = photo(c);
        const int cells = ((c.w + c.factor - 1) / c.factor) * ((c.h + c.factor - 1) / c.factor);
        std::vector<uint16_t> first; std::vector<float> a0, b0;
        for (int workers : {1, 3, 8}) {
            std::vector<uint16_t> out(in); std::vector<float> a(static_cast<size_t>(cells)), b(a);
            range551::Counts n;
            if (!range551::apply(out.data(), c.w, c.h, c.scale, c.white, c.push, c.lift, c.factor, a.data(), b.data(), workers, n)) { std::printf("%s DECLINED\n", c.name); good = false; continue; }
            if (workers == 1) { first = out; a0 = a; b0 = b; }
            else if (out != first || std::memcmp(a.data(), a0.data(), a.size() * 4) || std::memcmp(b.data(), b0.data(), b.size() * 4)) { std::printf("%s: %d workers differ\n", c.name, workers); good = false; }
            if (workers == 1) std::printf("%s white %lld -> %lld ", c.name, static_cast<long long>(n.before), static_cast<long long>(n.after));
        }
        const std::vector<double> want = plain(c, in);
        double worst = 0;
        for (size_t i = 0; i < first.size(); ++i) worst = std::max(worst, std::fabs(first[i] - want[i]));
        std::printf("worst %.2f codes, hash %016llx\n", worst, static_cast<unsigned long long>(hash(first.data(), first.size() * 2)));
        good &= worst < 1;    // half a code is the rounding itself
    }
    // Requests it must refuse, with the photo untouched.
    std::vector<uint16_t> p(300, 7), q(p); std::vector<float> s(100), o(100); range551::Counts n;
    const double white[3] = {.5, 1, .5}, none[3] = {.5, 0, .5};
    good &= !range551::apply(p.data(), 10, 10, 1, none, 1, 1, 1, s.data(), o.data(), 2, n) && !range551::apply(p.data(), 10, 10, 1, white, .5, 1, 1, s.data(), o.data(), 2, n)
            && !range551::apply(p.data(), 10, 10, 0, white, 1, 1, 1, s.data(), o.data(), 2, n) && !range551::apply(p.data(), 10, 10, 1, white, 1, 5, 1, s.data(), o.data(), 2, n)
            && !range551::apply(nullptr, 10, 10, 1, white, 1, 1, 1, s.data(), o.data(), 2, n) && p == q;
    if (argc > 1) {
        Case c{"12MP", 4096, 3072, 1.31, 2.0, 1, 4, {.52, 1, .61}, 0};
        std::vector<uint16_t> in = photo(c); std::vector<float> a(1024 * 768), b(a);
        for (int k = 0; k < 3; ++k) { auto t = std::chrono::steady_clock::now(); range551::apply(in.data(), c.w, c.h, c.scale, c.white, c.push, c.lift, 4, a.data(), b.data(), std::atoi(argv[1]), n);
            std::printf("12 MP %lld ms\n", static_cast<long long>(std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t).count())); }
    }
    std::puts(good ? "OK" : "FAILED");
    return good ? 0 : 1;
}
