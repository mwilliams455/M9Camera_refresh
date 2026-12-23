// M9STEPS492 exactness check, part 1: the steps around the demosaic.
// Usage: steps492 [--quick]      compares the native steps with the code they replaced
//        built as a library, m9_test_* let a script compare them with OpenCV itself.
#include "m9color_jni.cpp"
#include <cstdio>

static int failures = 0, cases = 0;
static void report(bool same, const char* what) {
    ++cases;
    failures += !same;
    if (!same) std::printf("DIFFERENT: %s\n", what);
}
static uint64_t state = 492;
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
    c.ppToXyz = {0.7976749, 0.1351917, 0.0313534, 0.2880402, 0.7118741, 0.0000857, 0.0, 0.0, 0.8252100};
    c.adapt50To65 = {0.9555766, -0.0230393, 0.0631636, -0.0282895, 1.0099416, 0.0210077, 0.0122982, -0.0204830, 1.3299098};
    c.xyz2Srgb = {3.2404542, -1.5371385, -0.4985314, -0.9692660, 1.8760108, 0.0415560, 0.0556434, -0.2040259, 1.0572252};
    c.hueDivisions = 90;
    c.satDivisions = 30;
    for (int i = 0; i < 2700; ++i)
        for (double v : {kind ? 3. * unit() - 1.5 : 0.0, kind ? .8 + .4 * unit() : 1.0, kind ? .9 + .2 * unit() : 1.0}) c.hsm.push_back(v);
    c.settleHsm486();
    return c;
}

// M9ShadingParallel1A.rows(), line for line.
static void shadeAsBefore(uint16_t* norm16, int width, int height, const double* gains, int mapW, int mapH,
                          double representationScale, const int* planes, int64_t& aboveNominal, int64_t& postClip) {
    const double xScale = width > 1 ? (mapW - 1.0) / (width - 1.0) : 0.0, yScale = height > 1 ? (mapH - 1.0) / (height - 1.0) : 0.0;
    for (int y = 0; y < height; y++) {
        double gy = y * yScale;
        int y0 = (int) std::floor(gy), y1 = std::min(mapH - 1, y0 + 1);
        double fy = gy - y0;
        int row = y * width, planeBase = (y & 1) * 2;
        for (int x = 0; x < width; x++) {
            const double gx = x * xScale;
            int x0 = (int) std::floor(gx), x1 = std::min(mapW - 1, x0 + 1);
            double fx = gx - x0;
            int plane = planes[planeBase + (x & 1)];
            int i00 = ((y0 * mapW + x0) * 4) + plane, i01 = ((y0 * mapW + x1) * 4) + plane,
                    i10 = ((y1 * mapW + x0) * 4) + plane, i11 = ((y1 * mapW + x1) * 4) + plane;
            double g0 = gains[i00] + fx * (gains[i01] - gains[i00]), g1 = gains[i10] + fx * (gains[i11] - gains[i10]),
                    gain = g0 + fy * (g1 - g0);
            int index = row + x;
            double normalized = (norm16[index] & 0xffff) / 65535.0, correctedLinear = normalized * gain;
            if (correctedLinear > 1.0) aboveNominal++;
            double represented = correctedLinear / representationScale;
            if (represented < -1e-12 || represented > 1.0 + 1e-12) postClip++;
            represented = std::max(0.0, std::min(1.0, represented));
            norm16[index] = (uint16_t) (int) std::floor(represented * 65535.0 + 0.5);
        }
    }
}

static void shading(bool quick) {
    for (int round = 0; round < (quick ? 40 : 400); ++round) {
        const int w = round % 7 == 0 ? 2 + pick(9) : 16 + pick(quick ? 700 : 2300), h = 2 + pick(quick ? 90 : 300);
        const int mw = round % 5 == 0 ? 1 + pick(3) : 1 + pick(40), mh = round % 5 == 1 ? 1 + pick(3) : 1 + pick(40);
        std::vector<double> gains(size_t(mw) * mh * 4);
        double most = 0;
        for (double& g : gains) { g = float(1 + 2.5 * unit() * unit()); most = std::max(most, g); }
        const double scale = round % 11 == 0 ? most * .7 : most;      // too small a scale must count what it clips
        std::vector<uint16_t> a(size_t(w) * h), b;
        for (auto& v : a) v = uint16_t(round % 3 ? pick(65536) : (pick(2) ? 65535 : pick(40)));
        b = a;
        int planes[4] = {0, 1, 2, 3};
        if (round & 1) for (int& p : planes) p = pick(4);
        steps492::ShadeCounts counts;
        int64_t above = 0, post = 0;
        const bool ran = steps492::shade(a.data(), w, h, gains.data(), mw, mh, scale, planes, 1 + pick(8), counts);
        shadeAsBefore(b.data(), w, h, gains.data(), mw, mh, scale, planes, above, post);
        report(ran && a == b && counts.above == above && counts.post == post, "lens shading");
    }
}

static void meter(bool quick) {
    for (int round = 0; round < (quick ? 60 : 500); ++round) {
        const ColorContext c = photo(round % 4 == 3);
        const int w = 1 + pick(round % 9 == 0 ? 6 : (quick ? 300 : 900)), h = 1 + pick(round % 9 == 0 ? 6 : (quick ? 200 : 600));
        const int kind = pick(6), top = 1 + pick(65535);
        std::vector<uint16_t> cam(size_t(w) * h * 3);
        for (size_t i = 0; i < cam.size(); i += 3) for (int k = 0; k < 3; ++k)
            cam[i + size_t(k)] = uint16_t(kind == 0 ? pick(65536) : kind == 1 ? top : kind == 2 ? 0 : kind == 3 ? (pick(3) ? 0 : pick(top))
                    : kind == 4 ? (pick(12) * top / 12) : std::min(65535, int(top * unit() * unit() * unit())));
        std::vector<double> rows(size_t(h), 1.0), columns(size_t(w), 1.0);
        for (int y = 0; y < h; ++y) { const double r = (y - h / 2.0) / (h / 2.0); rows[size_t(y)] = std::exp(-(r * r) / .5); }
        for (int x = 0; x < w; ++x) { const double r = (x - w / 2.0) / (w / 2.0); columns[size_t(x)] = std::exp(-(r * r) / .5); }
        double a[3] = {-1, -1, -1}, b[3] = {-2, -2, -2};
        int64_t t[8], u[8];
        const auto* in = reinterpret_cast<const jshort*>(cam.data());
        const bool ran = steps492::statistics(c, in, w * h, w, rows.data(), columns.data(), a, t);
        meterTc20WeightedSelectScalar(c, in, w * h, w, h, rows.data(), columns.data(), b, u);
        report(ran && !std::memcmp(a, b, sizeof a), "meter median, P98 and count");
    }
}

extern "C" int m9_test_restore(uint16_t* samples, int64_t count, double scale) { return steps492::restore(samples, count, scale, 3); }
extern "C" int m9_test_shrink(const uint16_t* source, int64_t step, int sw, int sh, uint16_t* target, int dw, int dh) {
    return steps492::shrink(source, step, sw, sh, target, dw, dh, 3);
}
// Fixed answers for the script that runs the phone's own OpenCV routine: one shrink from files.
static int shrinkFile(char** v) {
    const int sw = std::atoi(v[0]), sh = std::atoi(v[1]), dw = std::atoi(v[2]), dh = std::atoi(v[3]);
    std::vector<uint16_t> in(size_t(sw) * sh * 3), out(size_t(dw) * dh * 3);
    FILE* f = std::fopen(v[4], "rb");
    if (!f || std::fread(in.data(), 2, in.size(), f) != in.size()) return 2;
    std::fclose(f);
    if (!steps492::shrink(in.data(), int64_t(sw) * 3, sw, sh, out.data(), dw, dh, 2)) return 3;
    f = std::fopen(v[5], "wb");
    std::fwrite(out.data(), 2, out.size(), f);
    return std::fclose(f);
}

int main(int argc, char** argv) {
    if (argc == 8 && !std::strcmp(argv[1], "--shrink")) return shrinkFile(argv + 2);
    const bool quick = argc > 1 && !std::strcmp(argv[1], "--quick");
    shading(quick);
    meter(quick);
    std::printf("M9STEPS492: %d comparisons, %d different\n", cases, failures);
    return failures ? 1 : 0;
}
