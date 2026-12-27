// MONOGRAIN516 on made pictures, with the app's own code. Prints a hash of every picture made on its last line.
//   grain516          everything, on small pictures
//   grain516 full     adds a 50 MP picture and its time
#include "monoGrain516.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <random>
#include <string>

using namespace monograin516;
typedef std::vector<float> Grey;
static const int TONES[7][2] = {{128, 128}, {130, 125}, {131, 123}, {127, 130}, {126, 132}, {128, 129}, {128, 131}};   // MonoToning1A
static uint64_t hash = 1469598103934665603ull;
static int failures = 0;
static void check(bool ok, const std::string& what) { printf("%s %s\n", ok ? "ok  " : "FAIL", what.c_str()); if (!ok) ++failures; }
static std::string n(double v) { char b[32]; snprintf(b, sizeof b, "%.3f", v); return b; }

struct Shift { int r, g, b; };
/** What a tone adds to red, green and blue: the usual conversion, rounded. Not taken from the code under test. */
static Shift shift(int tone) { const double cr = TONES[tone][0] - 128, cb = TONES[tone][1] - 128;
    return {int(std::lround(1.402 * cr)), int(-std::lround(.344136 * cb + .714136 * cr)), int(std::lround(1.772 * cb))}; }

struct Picture { int w, h, stride; std::vector<uint8_t> p; };
static Picture paint(const Grey& g, int w, int h, int tone = 0, int spare = 0) {
    Picture q{w, h, w * 4 + spare, {}}; q.p.assign(size_t(q.stride) * h, 0x5a); const Shift t = shift(tone);
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        const int v = level(g[size_t(y) * w + x]); uint8_t* o = &q.p[size_t(y) * q.stride + size_t(x) * 4];
        o[0] = uint8_t(limited(v + t.r)); o[1] = uint8_t(limited(v + t.g)); o[2] = uint8_t(limited(v + t.b)); o[3] = uint8_t(200 + (x + y) % 50);
    }
    return q;
}
static int go(Picture& q, Stats& st, int threads = 4) {
    const int s = run(q.p.data(), q.w, q.h, q.stride, threads, TONES, 7, st);
    for (uint8_t v : q.p) hash = (hash ^ v) * 1099511628211ull;
    return s;
}
static float at(const Picture& q, int x, int y) { return q.p[size_t(y) * q.stride + size_t(x) * 4]; }
static double mean(const Picture& q, int x0, int y0, int w, int h) { double s = 0; for (int y = y0; y < y0 + h; ++y) for (int x = x0; x < x0 + w; ++x) s += at(q, x, y); return s / w / h; }
static double spread(const Picture& q, int x0, int y0, int w, int h) {
    const double m = mean(q, x0, y0, w, h); double s = 0; for (int y = y0; y < y0 + h; ++y) for (int x = x0; x < x0 + w; ++x) s += (at(q, x, y) - m) * (at(q, x, y) - m);
    return std::sqrt(s / w / h);
}
/** Grain as a demosaiced, sharpened picture has it: most of it from pixel to pixel, some a few pixels across. */
struct Grain {
    std::mt19937 r{516};
    float one() { float s = 0; for (int i = 0; i < 12; ++i) s += float(r() >> 8) / 16777216.f; return s - 6.f; }
    Grey make(int w, int h, float size) {
        Grey a(size_t(w) * h), b(size_t(w) * h), o(size_t(w) * h); for (float& v : a) v = one(); for (float& v : b) v = one();
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
            float s = 0; for (int j = -2; j <= 2; ++j) for (int i = -2; i <= 2; ++i) s += b[size_t(std::max(0, std::min(h - 1, y + j))) * w + std::max(0, std::min(w - 1, x + i))];
            o[size_t(y) * w + x] = size * (.95f * a[size_t(y) * w + x] + .3f * s / 5.f);
        }
        return o;
    }
};
static Grey scene(int w, int h, const std::function<float(int, int)>& f) { Grey g(size_t(w) * h); for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) g[size_t(y) * w + x] = f(x, y); return g; }
static Grey plus(Grey a, const Grey& b) { for (size_t i = 0; i < a.size(); ++i) a[i] += b[i]; return a; }
/** The spread of the means of n x n pixels: what is left of the grain at a larger size. */
static double coarse(const Picture& q, int x0, int y0, int w, int h, int n) {
    double s = 0, e = 0; int k = 0;
    for (int y = y0; y + n <= y0 + h; y += n) for (int x = x0; x + n <= x0 + w; x += n) { const double m = mean(q, x, y, n, n); s += m; e += m * m; ++k; }
    return std::sqrt(e / k - (s / k) * (s / k));
}
/** How much of a pattern the picture carries. */
static double carries(const Picture& q, const Grey& pattern, int x0, int y0, int w, int h) {
    double s = 0, e = 0, m = 0; for (int y = y0; y < y0 + h; ++y) for (int x = x0; x < x0 + w; ++x) m += pattern[size_t(y) * q.w + x];
    m /= double(w) * h;
    for (int y = y0; y < y0 + h; ++y) for (int x = x0; x < x0 + w; ++x) { const double p = pattern[size_t(y) * q.w + x] - m; s += p * at(q, x, y); e += p * p; }
    return s / e;
}

int main(int argc, char** argv) {
    Grain grain; Stats st;
    {   // Four brightness steps under grain.
        const int w = 1024, h = 768; const float steps[4] = {40, 90, 150, 215};
        const Grey flat = scene(w, h, [&](int x, int) { return steps[x / 256]; });
        for (float size : {1.6f, 5.f}) {
            Picture before = paint(plus(flat, grain.make(w, h, size)), w, h), after = before; const int s = go(after, st);
            double least = 1, most = 0, moved = 0;
            for (int i = 0; i < 4; ++i) {
                const double r = spread(after, 256 * i + 40, 40, 176, 688) / spread(before, 256 * i + 40, 40, 176, 688);
                least = std::min(least, r); most = std::max(most, r);
                moved = std::max(moved, std::fabs(mean(after, 256 * i + 40, 40, 176, 688) - mean(before, 256 * i + 40, 40, 176, 688)));
            }
            check(s == 0 && st.applied && least > .56 && most < .70, "grain of " + n(size) + " is softer: from " + n(least) + " to " + n(most) + " of it stays");
            check(moved < .06, "and the brightness of each step stays, within " + n(moved));
        }
    }
    {   // Grain of every size, differently strong at each brightness.
        const int w = 1024, h = 1024; const float steps[4] = {40, 90, 150, 215}, strong[4] = {6.f, 2.f, 5.f, 2.5f};
        const Grey fine = grain.make(w, h, 1.f), big = grain.make(w / 4, h / 4, 1.f);
        const auto wide = [&](int x, int y) {   // four times as wide, without steps
            const float u = std::max(0.f, std::min(w / 4 - 1.001f, (x + .5f) / 4 - .5f)), v = std::max(0.f, std::min(h / 4 - 1.001f, (y + .5f) / 4 - .5f)); const int i = int(u), j = int(v);
            const float a = u - i, b = v - j; const float* p = &big[size_t(j) * (w / 4) + i]; const int n = w / 4;
            return (p[0] * (1 - a) + p[1] * a) * (1 - b) + (p[n] * (1 - a) + p[n + 1] * a) * b; };
        Picture before = paint(scene(w, h, [&](int x, int y) { return steps[x / 256] + strong[x / 256] * (fine[size_t(y) * w + x] + .35f * wide(x, y)); }), w, h), after = before; go(after, st);
        const double least[3] = {.58, .55, .60}, most[3] = {.70, .73, .82};
        for (int s = 0; s < 3; ++s) {
            double lo = 9, hi = 0; for (int i = 0; i < 4; ++i) { const double v = coarse(after, 256 * i + 24, 24, 208, 976, 1 << s) / coarse(before, 256 * i + 24, 24, 208, 976, 1 << s); lo = std::min(lo, v); hi = std::max(hi, v); }
            check(lo > least[s] && hi < most[s], "grain " + std::to_string(1 << s) + " wide, by brightness: from " + n(lo) + " to " + n(hi) + " of it stays");
        }
        // What was taken away sits where the grain was: moving it a pixel either way fits less, and equally so.
        double fits[2][3] = {}; const auto low = [&](const Picture& q, int x, int y) { return mean(q, x - 2, y - 2, 5, 5); };
        for (int y = 24; y < h - 24; y += 3) for (int x = 24; x < 232; x += 2) {
            const double gone = low(before, x, y) - low(after, x, y);
            for (int d = -1; d <= 1; ++d) { fits[0][d + 1] += gone * (low(before, x + d, y) - 40); fits[1][d + 1] += gone * (low(before, x, y + d) - 40); }
        }
        for (auto& f : fits) check(f[1] > f[0] && f[1] > f[2] && std::fabs(f[0] - f[2]) < .03 * f[1], "larger grain is taken away in its place: " + n(f[0] / f[1]) + " and " + n(f[2] / f[1]) + " a pixel off");
    }
    {   // An edge, a line and texture in part of a grainy picture.
        const int w = 1024, h = 768;
        const Grey detail = scene(w, h, [](int x, int y) {
            if (x < 256) return x < 128 ? 60.f : 170.f;
            if (x < 512) return x == 384 ? 190.f : 120.f;
            if (x < 768 && y < 384) return 120.f + 14.f * float(std::sin(x * 1.3) * std::sin(y * 1.1));
            return 120.f; });
        const Picture clean = paint(detail, w, h); const Grey g = grain.make(w, h, 2.f);
        Picture before = paint(plus(detail, g), w, h), after = before; go(after, st);
        double step = 0, line = 0; for (int y = 40; y < h - 40; ++y) { step += at(after, 128, y) - at(after, 127, y); line += at(after, 384, y) - (at(after, 382, y) + at(after, 386, y)) / 2; }
        step /= h - 80; line /= h - 80;
        const double texture = carries(after, detail, 540, 30, 200, 320) / carries(before, detail, 540, 30, 200, 320);
        check(step > 108.5 && step < 111.5, "an edge of 110 stays " + n(step));
        check(line > 68, "a line of 70 stays " + n(line));
        check(texture > .96, "texture keeps " + n(texture));
        check(spread(after, 800, 440, 180, 280) / spread(before, 800, 440, 180, 280) < .70, "while the plain part beside it is softer");
        const double far = spread(before, 800, 440, 180, 280); double worst = 0;
        for (int y = 40; y < h - 40; ++y) for (int x = 100; x < 156; ++x) worst = std::max(worst, double(std::fabs(at(after, x, y) - at(clean, x, y))));
        check(worst < 7 * far, "no ringing beside the edge: " + n(worst));
    }
    {   // Clean pictures filled with texture. It is told from grain by its mix of sizes, or by being strong here and weak there.
        // What is left: texture as fine as the pixels and equally strong everywhere. It is softened as grain would be, and no more.
        const int w = 1024, h = 1024; const Grey a = grain.make(w, h, 1.f), none = grain.make(w, h, .3f);
        const auto lens = [&](int r) { Grey o(a.size()); for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
            float s = 0; for (int j = -r; j <= r; ++j) for (int i = -r; i <= r; ++i) s += a[size_t(std::max(0, std::min(h - 1, y + j))) * w + std::max(0, std::min(w - 1, x + i))] * float((r + 1 - std::abs(i)) * (r + 1 - std::abs(j)));
            o[size_t(y) * w + x] = s / float((r + 1) * (r + 1)); } return o; };
        const struct { const char* name; Grey from; bool uneven; double least, most; } all[] = {
            {"even texture through a lens", lens(2), false, .99, 1.01}, {"uneven texture as fine as the pixels", a, true, .93, 1.01}, {"even texture as fine as the pixels", a, false, .60, .75}};
        for (const auto& t : all) {
            const Grey pattern = scene(w, h, [&](int x, int y) { return t.from[size_t(y) * w + x] * (t.uneven ? 2.f + 16.f * float(x) / w : 9.f); });
            Picture before = paint(plus(scene(w, h, [](int, int) { return 128.f; }), plus(pattern, none)), w, h), after = before; go(after, st);
            const double kept = carries(after, pattern, 512, 40, 480, 940) / carries(before, pattern, 512, 40, 480, 940);
            check(kept > t.least && kept < t.most, std::string(t.name) + " all over a clean picture keeps " + n(kept));
        }
    }
    {   // A brightness too rare to be measured takes its grain from its neighbours; soft shapes at one brightness are not grain.
        const int w = 1024, h = 768; const Grey fine = grain.make(w, h, 2.5f), big = grain.make(w / 8, h / 8, 1.f);
        const Grey shapes = scene(w, h, [&](int x, int y) {
            const float u = std::min(w / 8 - 1.001f, x / 8.f), v = std::min(h / 8 - 1.001f, y / 8.f); const int i = int(u), j = int(v), n = w / 8; const float a = u - i, b = v - j, *p = &big[size_t(j) * n + i];
            return x < 700 ? 0.f : 6.f * ((p[0] * (1 - a) + p[1] * a) * (1 - b) + (p[n] * (1 - a) + p[n + 1] * a) * b); });
        const Grey base = scene(w, h, [](int x, int y) { return x >= 700 ? 200.f : x >= 64 && x < 192 && y >= 64 && y < 192 ? 130.f : 60.f; });
        Picture before = paint(plus(plus(base, shapes), fine), w, h), after = before; st = Stats(); go(after, st);
        const double rare = spread(after, 72, 72, 112, 112) / spread(before, 72, 72, 112, 112), kept = carries(after, shapes, 740, 40, 260, 688) / carries(before, shapes, 740, 40, 260, 688);
        check(rare > .56 && rare < .72, "grain in a small patch of its own brightness: " + n(rare) + " stays");
        check(kept > .94, "soft shapes at one brightness keep " + n(kept));
    }
    {   // Texture nearly everywhere and little that is calm: the calm places say what grain is.
        const int w = 1024, h = 1024; const Grey a = grain.make(w, h, 9.f), none = grain.make(w, h, 1.2f);
        Picture before = paint(scene(w, h, [&](int x, int y) { return 128.f + (x < 896 ? a[size_t(y) * w + x] : none[size_t(y) * w + x]); }), w, h), after = before; go(after, st);
        const double kept = carries(after, a, 40, 40, 800, 940) / carries(before, a, 40, 40, 800, 940);
        check(kept > .97, "texture over seven eighths of a picture keeps " + n(kept));
    }
    {   // Dots of a faulty sensor pixel in a calm place, some of them where the blocks meet. No speck of this grain is one.
        const int w = 1024, h = 768; Grey g = grain.make(w, h, 2.f); for (float& v : g) v = 70 + std::max(-3.6f, std::min(3.6f, v));
        std::vector<std::pair<int, int>> spots; int n14 = 0;
        for (int y : {126, 127, 128, 129, 131, 250, 255, 256, 257, 383, 384, 385, 500, 700}) spots.emplace_back(60 + 70 * n14++, y);
        for (int i = 0; i < 28; ++i) { const int x[] = {503, 511, 512, 520}; spots.emplace_back(x[i % 4], 30 + 24 * i); }
        for (auto s : spots) { float* p = &g[size_t(s.second) * w + s.first]; p[0] = 150; for (int d : {-1, 1, -w, w}) p[d] = 70 + 26; }
        Picture before = paint(g, w, h), after = before; st = Stats(); go(after, st); double was = 0, is = 0, worst = 0;
        for (auto s : spots) { was += at(before, s.first, s.second) - 70; is += at(after, s.first, s.second) - 70; worst = std::max(worst, double(at(after, s.first, s.second) - 70) / (at(before, s.first, s.second) - 70)); }
        was /= double(spots.size()); is /= double(spots.size());
        // A dot beside a block's edge is softened on both sides of it.
        double side = 0, sided = 0; for (auto s : spots) if (s.first == 511 || s.first == 512) { const int x = 1023 - s.first; side += at(before, x, s.second) - 70; sided += at(after, x, s.second) - 70; }
        check(sided / side < .75, "nor its neighbour in the next block: " + n(sided / side));
        const double calm = spread(after, 70, 70, 60, 60) / spread(before, 70, 70, 60, 60);
        check(is / was < calm + .06, "a lone dot stands out no more than before: " + n(is / was) + " of it stays, and " + n(calm) + " of the grain");
        check(worst < calm + .12, "nor does any single one: " + n(worst));
        check(st.dots == int64_t(spots.size()), "each was found once: " + std::to_string(st.dots) + " of " + std::to_string(spots.size()));
    }
    {   // Every tone, from black to white, with spare bytes at the end of the rows.
        const int w = 700, h = 520; const Grey g = plus(scene(w, h, [&](int x, int) { return 275.f * x / w - 10.f; }), grain.make(w, h, 3.f));
        Picture grey = paint(g, w, h); go(grey, st);
        for (int t = 1; t < 7; ++t) {
            Picture q = paint(g, w, h, t, 24); const Picture before = q; const int s = go(q, st); const Shift tone = shift(t);
            bool same = s == 0 && st.applied, rest = true;
            for (int y = 0; y < h; ++y) {
                for (int x = 0; x < w; ++x) {
                    const int v = int(at(grey, x, y)); const uint8_t* p = &q.p[size_t(y) * q.stride + size_t(x) * 4];
                    same &= p[0] == limited(v + tone.r) && p[1] == limited(v + tone.g) && p[2] == limited(v + tone.b);
                    rest &= p[3] == before.p[size_t(y) * q.stride + size_t(x) * 4 + 3];
                }
                rest &= !std::memcmp(&q.p[size_t(y) * q.stride + size_t(w) * 4], &before.p[size_t(y) * q.stride + size_t(w) * 4], 24);
            }
            check(same, "tone " + std::to_string(t) + " is the grey result, toned"); check(rest, "and nothing else in memory changed");
        }
    }
    {   // Refused, or nothing to do: not a byte moves.
        const int w = 640, h = 480; const Grey g = plus(scene(w, h, [](int, int) { return 120.f; }), grain.make(w, h, 3.f));
        Picture q = paint(g, w, h); q.p[size_t(300) * q.stride + 4 * 200] ^= 9; Picture before = q; st = Stats();
        check(go(q, st) == -3 && !st.applied && q.p == before.p, "one coloured pixel: not a Monochrom picture, untouched");
        st = Stats(); q = paint(plus(scene(w, h, [](int, int) { return 120.f; }), grain.make(w, h, .35f)), w, h); before = q;
        check(go(q, st) == 0 && !st.applied && q.p == before.p, "grain nobody sees is left alone");
        for (float v : {0.f, 128.f, 255.f}) { st = Stats(); q = paint(scene(w, h, [&](int, int) { return v; }), w, h); before = q; check(go(q, st) == 0 && !st.applied && q.p == before.p, "one flat brightness " + n(v)); }
        for (int size : {1, 31, 255}) { st = Stats(); q = paint(Grey(size_t(size) * size, 99.f), size, size); before = q; check(go(q, st) == 0 && !st.applied && q.p == before.p, "a tiny picture " + std::to_string(size)); }
        q = paint(g, w, h); before = q; Stats s2;
        check(run(nullptr, w, h, w * 4, 4, TONES, 7, s2) == -2 && run(q.p.data(), w, h, w * 4 - 1, 4, TONES, 7, s2) == -2 && run(q.p.data(), 0, h, w * 4, 4, TONES, 7, s2) == -2
              && run(q.p.data(), w, h, w * 4, 4, nullptr, 7, s2) == -2 && run(q.p.data(), w, h, w * 4, 4, TONES, 0, s2) == -2 && q.p == before.p, "unusable input is refused");
    }
    {   // Any number of threads, and sizes that fit no block.
        for (auto size : {std::pair<int, int>{1031, 517}, {512, 1153}, {385, 900}}) {
            const int w = size.first, h = size.second; const Grey g = plus(scene(w, h, [&](int x, int y) { return 30.f + 180.f * float(x + y) / float(w + h); }), grain.make(w, h, 4.f));
            Picture one = paint(g, w, h); const int s = go(one, st, 1); bool same = s == 0 && st.applied; const int64_t dots = st.dots;
            for (int threads : {2, 3, 8, 99, -1}) { Picture q = paint(g, w, h); st = Stats(); same &= go(q, st, threads) == 0 && q.p == one.p && st.dots == dots; }
            check(same, std::to_string(w) + "x" + std::to_string(h) + " is the same on any number of threads");
            // The picture's own edge is softened like its middle.
            Picture before = paint(g, w, h); double was = 0, is = 0; for (int y = 1; y < h; ++y) for (int x : {0, w - 1}) { was += std::fabs(at(before, x, y) - at(before, x, y - 1)); is += std::fabs(at(one, x, y) - at(one, x, y - 1)); }
            check(is / was > .5 && is / was < .78, "and its edge is softened too: " + n(is / was));
        }
    }
    {   // An odd size is the next even one with its last column and row twice.
        const int w = 1031, h = 517; const Grey g = plus(scene(w, h, [&](int x, int) { return 60.f + 100.f * x / w; }), grain.make(w, h, 4.f));
        const Grey twice = scene(w + 1, h + 1, [&](int x, int y) { return g[size_t(std::min(y, h - 1)) * w + std::min(x, w - 1)]; });
        Picture odd = paint(g, w, h), even = paint(twice, w + 1, h + 1); go(odd, st); go(even, st); bool same = true;
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) same &= at(odd, x, y) == at(even, x, y);
        check(same, "an odd width and height lose nothing at the edge");
    }
    if (argc > 1 && !std::strcmp(argv[1], "full")) {
        const int w = 8192, h = 6144; const Grey g = plus(scene(w, h, [&](int x, int y) { return 20.f + 200.f * float(x) / w + ((x / 700 + y / 900) & 1 ? 25.f : 0.f); }), grain.make(w, h, 2.5f));
        Picture before = paint(g, w, h), q = before; st = Stats(); const int s = go(q, st);
        const double r = spread(q, 1000, 1000, 50, 300) / spread(before, 1000, 1000, 50, 300);
        check(s == 0 && st.applied && r > .5 && r < .75, "50 MP: " + n(r) + " of the grain stays"); printf("     %.0f ms on 4 threads\n", st.ms);
    }
    printf("%d failures\nhash %016llx\n", failures, (unsigned long long)hash);
    return failures ? 1 : 0;
}
