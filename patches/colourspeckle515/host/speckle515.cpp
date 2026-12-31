// COLOURSPECKLE515: what the step promises, on made-up pictures. speckle515 [full]
// Prints one line per check and a hash over every result, which must be the same on every processor; "full" adds 24 MP.
#include "colourSpeckle515.h"
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <string>

using namespace colourspeckle515;
static uint64_t gHash = 1469598103934665603ull;
static int gBad = 0;
static void check(bool ok, const char* what, double v = 0) { if (!ok) ++gBad; std::printf("%s %s (%.4g)\n", ok ? "ok  " : "FAIL", what, v); }

struct Random {   // the same numbers on every machine
    uint64_t s;
    uint32_t next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return uint32_t(s >> 24); }
    float even() { return (next() & 0xffff) / 65536.f - .5f; }
    float bell() { return (even() + even() + even() + even()) * 1.7320508f; }      // spread 1
};
struct Picture {
    int w, h, stride; std::vector<uint8_t> p;
    Picture() : Picture(1, 1) {}
    Picture(int w_, int h_, int pad = 0) : w(w_), h(h_), stride(w_ * 4 + pad), p(size_t(stride) * h_, 0xA7) {}
    uint8_t* at(int x, int y) { return p.data() + size_t(y) * stride + size_t(x) * 4; }
};
using Paint = std::function<void(int, int, float*)>;
/** Colour grain as a demosaic leaves it: soft, about three pixels across, spread 1. */
static std::vector<float> grain(int w, int h, Random& r) {
    std::vector<float> a(size_t(w) * h), b(a.size()); for (float& v : a) v = r.bell();
    for (int pass = 0; pass < 2; ++pass) {
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
            float s = 0; for (int j = -1; j <= 1; ++j) for (int i = -1; i <= 1; ++i) s += a[size_t((y + j + h) % h) * w + (x + i + w) % w];
            b[size_t(y) * w + x] = s / 9.f;
        }
        a.swap(b);
    }
    double n = 0; for (float v : a) n += double(v) * v; const float k = float(1. / std::sqrt(n / a.size())); for (float& v : a) v *= k; return a;
}
/** Paints r, g, b, then adds colour grain that leaves light and dark alone, and single-pixel light-dark grain. */
static Picture draw(int w, int h, const Paint& paint, float speckle, float light, int pad = 0, const Paint& stronger = nullptr) {
    Picture o(w, h, pad); Random r{88172645463325252ull}; std::vector<float> cb, cr;
    cb = grain(w, h, r); cr = grain(w, h, r); for (float& v : cb) v *= speckle; for (float& v : cr) v *= speckle;
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        float c[3]; paint(x, y, c); const size_t i = size_t(y) * w + x; const float l = r.bell() * light;
        float m[3] = {1, 1, 1}; if (stronger) stronger(x, y, m);       // BYCOLOUR544: times this much in Cb and Cr
        const float b = cb[i] * m[0], d = cr[i] * m[1];
        c[0] += l + d / .713f; c[2] += l + b / .564f;
        c[1] += l - d * (.299f / .713f / .587f) - b * (.114f / .564f / .587f);
        uint8_t* q = o.at(x, y); for (int k = 0; k < 3; ++k) q[k] = uint8_t(std::max(0.f, std::min(255.f, c[k] + .5f))); q[3] = uint8_t(x * 7 + y);
    }
    return o;
}
static Stats clean(Picture& a, int threads = 3) {
    Stats st; const int e = run(a.p.data(), a.w, a.h, a.stride, threads, st);
    if (e) { ++gBad; std::printf("FAIL status %d\n", e); }
    for (uint8_t b : a.p) gHash = (gHash ^ b) * 1099511628211ull;
    for (auto* s : {st.coarse[0], st.coarse[1], st.fine[0], st.fine[1]}) for (int b = 0; b < BINS; ++b) gHash = (gHash ^ uint64_t(s[b] * 100.f + .5f)) * 1099511628211ull;
    return st;
}
static float luma(const uint8_t* q) { return .299f * q[0] + .587f * q[1] + .114f * q[2]; }
struct Tone { double l = 0, cb = 0, cr = 0, spread = 0; };
static Tone tone(Picture& a, int x0, int y0, int x1, int y1) {
    Tone t; double n = 0, b2 = 0, r2 = 0;
    for (int y = y0; y < y1; ++y) for (int x = x0; x < x1; ++x) {
        const uint8_t* q = a.at(x, y); const double l = luma(q), b = (q[2] - l) * .564, r = (q[0] - l) * .713;
        t.l += l; t.cb += b; t.cr += r; b2 += b * b; r2 += r * r; ++n;
    }
    t.l /= n; t.cb /= n; t.cr /= n; t.spread = std::sqrt(std::max(0., b2 / n - t.cb * t.cb + r2 / n - t.cr * t.cr)); return t;
}

int main(int argc, char** argv) {
    const auto flat = [](float r, float g, float b) { return Paint([=](int, int, float* c) { c[0] = r; c[1] = g; c[2] = b; }); };
    {   // skin under a lamp: most of the speckle goes, the colour and the light stay
        Picture a = draw(960, 720, flat(196, 150, 118), 3.f, 2.f), b = a; const Stats st = clean(b);
        const Tone ta = tone(a, 40, 40, 920, 680), tb = tone(b, 40, 40, 920, 680);
        check(st.applied && st.block == 2, "speckle is found", st.coarse[0][4]);
        check(tb.spread < .35 * ta.spread, "two thirds of the speckle go", tb.spread / ta.spread);
        check(std::fabs(ta.cb - tb.cb) < .1 && std::fabs(ta.cr - tb.cr) < .1, "the colour stays", std::fabs(ta.cb - tb.cb) + std::fabs(ta.cr - tb.cr));
        float worst = 0; bool alpha = true;
        for (int y = 0; y < a.h; ++y) for (int x = 0; x < a.w; ++x) {
            worst = std::max(worst, std::fabs(luma(a.at(x, y)) - luma(b.at(x, y)))); alpha &= a.at(x, y)[3] == b.at(x, y)[3]; }
        check(worst <= .51f, "light and dark stay in every pixel", worst);
        check(alpha, "alpha stays");
    }
    {   // strong colours side by side at about the same brightness: the light cannot show the edge, the colour must
        const Paint two = [](int x, int, float* c) { if (x < 480) { c[0] = 190; c[1] = 60; c[2] = 60; } else { c[0] = 40; c[1] = 120; c[2] = 140; } };
        Picture a = draw(960, 720, two, 2.f, 1.f), b = a; clean(b); double worst = 0;
        for (int x = 440; x < 520; x += 2) { const Tone p = tone(a, x, 40, x + 2, 680), q = tone(b, x, 40, x + 2, 680);
            worst = std::max(worst, std::max(std::fabs(p.cb - q.cb), std::fabs(p.cr - q.cr))); }
        check(worst < 3., "an edge between two colours of one brightness stays sharp", worst);
    }
    {   // small coloured details: 12-pixel red dots on grey
        const Paint dots = [](int x, int y, float* c) { const int u = x % 60 - 30, v = y % 60 - 30; const bool in = u * u + v * v < 36; c[0] = in ? 200 : 120; c[1] = in ? 70 : 120; c[2] = in ? 60 : 120; };
        Picture a = draw(960, 720, dots, 2.f, 1.f), b = a; clean(b); double p = 0, q = 0;
        for (int y = 30; y < 700; y += 60) for (int x = 30; x < 940; x += 60) { p += tone(a, x - 3, y - 3, x + 4, y + 4).cr; q += tone(b, x - 3, y - 3, x + 4, y + 4).cr; }
        check(q > .95 * p, "small coloured details keep their colour", q / p);
    }
    {   // narrow stripes in two colours of one brightness: side by side they average out, and still must stay
        const Paint stripes = [](int x, int, float* c) { if (x / 2 % 2) { c[0] = 150; c[1] = 100; c[2] = 100; } else { c[0] = 90; c[1] = 126; c[2] = 124; } };
        Picture a = draw(960, 720, stripes, 2.f, 1.f), b = a; clean(b); double p = 0, q = 0;
        for (int x = 40; x < 900; x += 4) { p += tone(a, x + 2, 40, x + 4, 680).cr - tone(a, x, 40, x + 2, 680).cr; q += tone(b, x + 2, 40, x + 4, 680).cr - tone(b, x, 40, x + 2, 680).cr; }
        check(q > .97 * p, "narrow stripes in two colours of one brightness stay", q / p);
    }
    {   // lit glass in a dark room: the bright part is nothing but colour, and all of it is the subject
        const Paint glass = [](int x, int y, float* c) {
            if (x < 330 || x >= 630 || y < 210 || y >= 510) { c[0] = 40; c[1] = 36; c[2] = 32; return; }
            static const float kinds[4][3] = {{150, 118, 90}, {96, 134, 140}, {140, 112, 150}, {120, 132, 92}}; const float* t = kinds[(x / 22 + y / 18 * 3 + y / 36) % 4]; for (int i = 0; i < 3; ++i) c[i] = t[i]; };
        Picture a = draw(960, 720, glass, 2.f, 1.f), b = a; clean(b); double p = 0, q = 0;
        for (int y = 216; y < 504; y += 18) for (int x = 330; x < 616; x += 22) { const Tone t = tone(a, x + 4, y + 2, x + 18, y + 10), u = tone(b, x + 4, y + 2, x + 18, y + 10); p += std::hypot(t.cb, t.cr); q += std::hypot(u.cb, u.cr); }
        check(q > .97 * p, "small pieces of coloured glass in a dark room keep their colour", q / p);
    }
    {   // the speckle is measured over the whole picture, not from its clean top
        const Paint half = [](int, int y, float* c) { const float v = y < 200 ? 2 : 1; c[0] = 98 * v; c[1] = 75 * v; c[2] = 59 * v; };
        Picture a = draw(960, 720, half, 3.f, 2.f), b; for (int y = 0; y < 200; ++y) for (int x = 0; x < a.w; ++x) for (int k = 0; k < 3; ++k) a.at(x, y)[k] = uint8_t(k == 0 ? 196 : k == 1 ? 150 : 118);
        b = a; clean(b); const Tone ta = tone(a, 40, 260, 920, 680), tb = tone(b, 40, 260, 920, 680);
        check(tb.spread < .35 * ta.spread, "speckle below a clean part goes too", tb.spread / ta.spread);
    }
    {   // pure black says nothing about the speckle in the shadows next to it
        Picture a = draw(960, 720, flat(15, 13, 11), 2.f, .5f), b; for (int y = 0; y < 300; ++y) for (int x = 0; x < a.w; ++x) for (int k = 0; k < 3; ++k) a.at(x, y)[k] = 0;
        b = a; clean(b); const Tone ta = tone(a, 40, 340, 920, 680), tb = tone(b, 40, 340, 920, 680);
        check(tb.spread < .35 * ta.spread, "speckle in shadows beside pure black goes too", tb.spread / ta.spread);
    }
    {   // BYCOLOUR544: the noise that is speckle of 1.8 in grey is one of 5.2 in the blue of a yellow and of 3.2 in the red of a blue
        static const float kinds[3][3] = {{150, 150, 150}, {200, 180, 60}, {90, 160, 200}};
        const Paint paint = [](int x, int, float* c) { for (int i = 0; i < 3; ++i) c[i] = kinds[x / 320][i]; };
        const Paint more = [](int x, int, float* m) { m[0] = x / 320 == 1 ? 2.9f : 1.f; m[1] = x / 320 == 2 ? 1.8f : 1.f; };
        Picture a = draw(960, 720, paint, 1.8f, 1.5f, 0, more), b = a; clean(b);
        static const char* what[3] = {"in grey", "in yellow", "in blue"};
        for (int i = 0; i < 3; ++i) {
            const Tone p = tone(a, i * 320 + 30, 40, i * 320 + 290, 680), q = tone(b, i * 320 + 30, 40, i * 320 + 290, 680);
            check(q.spread < .35 * p.spread, (std::string("two thirds of the speckle go ") + what[i]).c_str(), q.spread / p.spread);
            check(std::hypot(p.cb - q.cb, p.cr - q.cr) < .1, (std::string("the colour stays ") + what[i]).c_str(), std::hypot(p.cb - q.cb, p.cr - q.cr));
        }
    }
    {   // a picture of nothing but yellow, or blue: the measure is that of a grey all the same, so nothing counts twice
        const Paint yellow = [](int, int, float* m) { m[0] = 2.9f; }, blue = [](int, int, float* m) { m[1] = 1.8f; };
        Picture a = draw(960, 720, flat(200, 180, 60), 1.8f, 1.5f, 0, yellow), b = draw(960, 720, flat(90, 160, 200), 1.8f, 1.5f, 0, blue);
        Picture g = draw(960, 720, flat(172, 172, 172), 1.8f, 1.5f), d = draw(960, 720, flat(144, 144, 144), 1.8f, 1.5f); const Stats y = clean(a), n = clean(g), u = clean(b), m = clean(d);
        check(std::fabs(y.coarse[0][10] / n.coarse[0][10] - 1) < .12, "a yellow picture tells the same speckle as a grey one", y.coarse[0][10] / n.coarse[0][10]);
        check(std::fabs(y.fine[0][10] / n.fine[0][10] - 1) < .12, "and the same fine speckle", y.fine[0][10] / n.fine[0][10]);
        check(std::fabs(u.coarse[1][9] / m.coarse[1][9] - 1) < .12, "a blue picture tells the same speckle as a grey one", u.coarse[1][9] / m.coarse[1][9]);
        check(std::fabs(u.fine[1][9] / m.fine[1][9] - 1) < .12, "and the same fine speckle there", u.fine[1][9] / m.fine[1][9]);
    }
    {   // speckle too faint to be seen in a grey is plain in a yellow of the same photo, also when the yellow is only its lower part
        const Paint more = [](int, int y, float* m) { m[0] = y >= 360 ? 2.9f : 1.f; };
        const Paint paint = [](int, int y, float* c) { c[0] = y >= 360 ? 200 : 172; c[1] = y >= 360 ? 180 : 172; c[2] = y >= 360 ? 60 : 172; };
        for (float strength : {.30f, 1.8f}) {
            Picture a = draw(960, 720, paint, strength, 1.f, 0, more), b = a; const Stats st = clean(b); const Tone p = tone(a, 40, 400, 920, 680), q = tone(b, 40, 400, 920, 680);
            check(q.spread < (strength < 1 ? .85 : .35) * p.spread, strength < 1 ? "faint speckle in a yellow below a grey goes too" : "speckle in a yellow below a grey goes", q.spread / p.spread);
        }
    }
    {   // small details in a yellow thing: orange dots, and stripes in two yellows, with the speckle a yellow has
        const Paint dots = [](int x, int y, float* c) { const int u = x % 60 - 30, v = y % 60 - 30; const bool in = u * u + v * v < 36; c[0] = in ? 225 : 200; c[1] = in ? 150 : 180; c[2] = in ? 40 : 60; };
        const Paint more = [](int, int, float* m) { m[0] = 2.9f; };
        Picture a = draw(960, 720, dots, 1.f, 1.f, 0, more), b = a; clean(b); double p = 0, q = 0;
        for (int y = 30; y < 700; y += 60) for (int x = 30; x < 940; x += 60) { p += tone(a, x - 3, y - 3, x + 4, y + 4).cr - tone(a, x - 20, y - 20, x - 12, y - 12).cr; q += tone(b, x - 3, y - 3, x + 4, y + 4).cr - tone(b, x - 20, y - 20, x - 12, y - 12).cr; }
        check(q > .95 * p, "small orange details in a yellow thing keep their colour", q / p);
        const Paint stripes = [](int x, int, float* c) { const bool in = x / 6 % 2; c[0] = in ? 194 : 206; c[1] = in ? 176 : 184; c[2] = in ? 113 : 7; };
        a = draw(960, 720, stripes, 1.f, 1.f, 0, more); b = a; clean(b); p = q = 0;
        for (int x = 48; x < 900; x += 12) { p += tone(a, x + 7, 40, x + 11, 680).cb - tone(a, x + 1, 40, x + 5, 680).cb; q += tone(b, x + 7, 40, x + 11, 680).cb - tone(b, x + 1, 40, x + 5, 680).cb; }
        check(q > .97 * p, "stripes in a pale and a strong yellow stay", q / p);
    }
    {   // nothing to do: the very same picture
        const Paint ramp = [](int x, int y, float* c) { c[0] = 40 + x * .15f; c[1] = 60 + y * .12f; c[2] = 180 - x * .1f; };
        Picture a = draw(960, 720, ramp, 0.f, 0.f), b = a; Stats st = clean(b); check(!st.applied && a.p == b.p, "a clean picture is returned untouched", st.coarse[0][3]);
        a = draw(960, 720, flat(128, 128, 128), 0.f, 9.f); b = a; st = clean(b); check(!st.applied && a.p == b.p, "a grey picture with grain is returned untouched", st.coarse[0][3]);
        a = draw(960, 720, flat(200, 180, 60), 0.f, 0.f); b = a; st = clean(b); check(!st.applied && a.p == b.p, "a clean yellow picture is returned untouched", st.coarse[0][10]);
    }
    {   // sizes, rows with padding, and any number of workers
        for (int extra : {0, 1, 2, 3}) for (int pad : {0, 20}) {
            Picture a = draw(330 + extra, 250 + extra, flat(150, 120, 90), 3.f, 2.f, pad), one = a, many = a;
            clean(one, 1); clean(many, 8); bool kept = true;
            for (int y = 0; y < a.h; ++y) for (int i = a.w * 4; i < a.stride; ++i) kept &= one.p[size_t(y) * a.stride + i] == 0xA7;
            check(one.p == many.p && one.p != a.p && kept, "one worker or eight, odd sizes, padding untouched", extra * 100 + pad);
        }
        for (int side : {1, 5, 31, 33}) { Picture a = draw(side, side, flat(150, 120, 90), 3.f, 2.f), b = a; const Stats st = clean(b); check(side >= 32 || (!st.applied && a.p == b.p), "a tiny picture is safe", side); }
        Stats st; Picture a = draw(64, 64, flat(9, 9, 9), 0, 0);
        check(run(nullptr, 64, 64, 256, 1, st) < 0 && run(a.p.data(), 64, 64, 255, 1, st) < 0 && run(a.p.data(), 0, 64, 256, 1, st) < 0, "bad input is refused");
    }
    if (argc > 1 && std::string(argv[1]) == "full") {   // from 24 MP the small copy is a quarter of the size
        Picture a = draw(6000, 4001, flat(196, 150, 118), 3.f, 2.f), b = a; const Stats st = clean(b, 8);
        const Tone ta = tone(a, 40, 40, 5900, 3900), tb = tone(b, 40, 40, 5900, 3900);
        check(st.applied && st.block == 4, "a large picture uses quarter size", st.block);
        check(tb.spread < .45 * ta.spread, "more than half of the speckle goes there too", tb.spread / ta.spread);
    }
    std::printf("%s hash %016llx\n", gBad ? "FAILED" : "PASSED", (unsigned long long)gHash);
    return gBad ? 1 : 0;
}
