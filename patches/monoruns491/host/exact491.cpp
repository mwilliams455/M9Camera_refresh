// MONORUNS491 against the separate steps it replaces: random photos (sizes, sensor patterns, crops,
// black and white levels, lens-shading maps, neutrals, grey weights, ISO, sharpness, curves, toning,
// turns, workers), every pixel, DNG sample and count. Usage: exact491 [photos] [seed]
#include "steps490.h"
#include <cstdlib>
#include <random>

extern "C" int AndroidBitmap_getInfo(JNIEnv*, jobject b, AndroidBitmapInfo* info) {
    const auto* const p = reinterpret_cast<Picture*>(b);
    *info = {}; info->width = p->width; info->height = p->height; info->stride = p->stride;
    info->format = ANDROID_BITMAP_FORMAT_RGBA_8888;
    return ANDROID_BITMAP_RESULT_SUCCESS;
}
extern "C" int AndroidBitmap_lockPixels(JNIEnv*, jobject b, void** pixels) {
    *pixels = reinterpret_cast<Picture*>(b)->pixels; return ANDROID_BITMAP_RESULT_SUCCESS;
}
extern "C" int AndroidBitmap_unlockPixels(JNIEnv*, jobject) { return ANDROID_BITMAP_RESULT_SUCCESS; }

// M9CfaResolver.lensShadingChannelAt
int shadingChannel(int x, int y, int cfa, int ox, int oy) {
    const int px = (x + ox) & 1, py = (y + oy) & 1;
    const int redX = cfa == 1 || cfa == 3 ? 1 : 0, redY = cfa == 2 || cfa == 3 ? 1 : 0;
    if (px == redX && py == redY) return 0;
    if (px != redX && py != redY) return 3;
    return py == 0 ? 1 : 2;
}

int main(int n, char** a) {
    const int cases = n > 1 ? atoi(a[1]) : 2000, seed = n > 2 ? atoi(a[2]) : 1;
    std::mt19937_64 r(static_cast<uint64_t>(seed));
    const auto pick = [&](int lo, int hi) { return lo + static_cast<int>(r() % static_cast<uint64_t>(hi - lo + 1)); };
    const auto real = [&](double lo, double hi) { return lo + (hi - lo) * (r() >> 11) * 0x1p-53; };
    long failures = 0, declined = 0, sharpened = 0, planes = 0, quarter = 0;
    for (int k = 0; k < cases; ++k) {
        Scene s;
        const int size = pick(0, 9);
        s.w = size < 3 ? pick(1, 12) : (size < 9 ? pick(8, 700) : pick(500, 1500));
        s.h = size < 3 ? pick(1, 12) : (size < 9 ? pick(8, 330) : pick(150, 420));
        s.cfa = pick(0, 1) ? 0 : pick(0, 3); s.ox = pick(0, 2) ? 0 : pick(0, 3); s.oy = pick(0, 2) ? 0 : pick(0, 3);
        const int whites[] = {1023, 1023, 4095, 16383, 65535, 2, 700}; s.white = whites[pick(0, 6)];
        s.rotation = pick(0, 7) * 90 - 360; s.workers = pick(1, 8); s.pad = static_cast<uint32_t>(pick(0, 2) ? 0 : pick(1, 9) * 4);
        const float base = pick(0, 5) ? s.white / 16.0f : 0.0f;
        for (int i = 0; i < 4; ++i) s.black.push_back(pick(0, 1) ? base : static_cast<float>(base * real(0.5, 1.5)));
        s.cols = pick(0, 4) ? pick(2, 40) : 1; s.rows = pick(0, 4) ? pick(2, 40) : 1;
        const int shape = pick(0, 5); const double top = real(1.0, 6.0);
        for (int i = 0; i < s.cols * s.rows * 4; ++i) s.gains.push_back(shape == 0 ? 1.0f : shape == 1 ? 2.5f : static_cast<float>(real(shape == 2 ? 0.2 : 1.0, top)));
        s.neutral[0] = static_cast<float>(real(0.2, 1.3)); s.neutral[1] = pick(0, 3) ? 1.0f : static_cast<float>(real(0.5, 1.5)); s.neutral[2] = static_cast<float>(real(0.2, 1.3));
        const bool wild = pick(0, 9) == 0;
        for (float& v : s.weights) v = static_cast<float>(real(wild ? -0.6 : -0.05, wild ? 2.5 : 0.9));
        s.weights[1] = std::max(s.weights[1], 0.1f);
        // MONOFILTER511: through a colour filter red counts up to four times and green or blue can count against it.
        if (pick(0, 3) == 0) { s.weights[0] = static_cast<float>(real(0.4, 4.0)); s.weights[1] = static_cast<float>(real(-0.2, 0.8)); s.weights[2] = static_cast<float>(real(-0.15, 0.3)); }
        s.selector = pick(-1, 5); s.iso = pick(0, 5) ? 1 << pick(5, 14) : pick(-3, 20000); s.dng = pick(0, 3) != 0;
        if (pick(0, 1)) { s.cr = pick(0, 255); s.cb = pick(0, 255); }
        if (pick(0, 2)) for (int i = 0; i < 2048; ++i) s.curve.push_back(static_cast<jbyte>(shape & 1 ? i / 8 : pick(0, 255)));
        s.raw.resize(static_cast<size_t>(s.w) * s.h * 2);
        // Smooth, busy, flat, clipped and full-range scenes.
        const int scene = pick(0, 6); const double level = real(0.0, 1.0), slope = real(-1.0, 1.0), noise = std::pow(10.0, real(-4, -0.5));
        for (int y = 0; y < s.h; ++y) for (int x = 0; x < s.w; ++x) {
            double v;
            if (scene == 0) v = real(0.0, 1.0);
            else if (scene == 1) v = 0.0;
            else if (scene == 2) v = 1.0;
            else if (scene == 3) v = ((x / 5 + y / 3) & 1) ? 1.0 : 0.02;
            else v = level + slope * x / s.w + 0.3 * std::sin(y * 0.2) + noise * real(-1, 1);
            int code = static_cast<int>(base + std::max(0.0, std::min(1.05, v)) * (s.white - base));
            if (scene == 6 && pick(0, 40) == 0) code = pick(0, 65535);
            const uint16_t sample = static_cast<uint16_t>(std::max(0, std::min(65535, code)));
            std::memcpy(&s.raw[(static_cast<size_t>(y) * s.w + x) * 2], &sample, 2);
        }
        const Shot was = oldRoute(s); const std::string before = raised;
        int status = 1; const Shot is = newRoute(s, &status);
        std::string d;
        if (!before.empty()) d = "the separate steps failed: " + before;
        else if (was.post != 0) { if (status != -10) d = "headroom loss not reported"; ++declined; }
        else if (status != 0) d = "declined with " + std::to_string(status);
        else {
            d = difference(was, is);
            if (d.empty() && is.corrected != was.corrected) d = "corrected count";
            sharpened += was.sharp[6] > 0 && s.w > 4 && s.h > 4; planes += s.dng; quarter += was.bw != static_cast<uint32_t>(s.w) || (s.rotation / 90 & 1);
        }
        if (!d.empty() && ++failures <= 12)
            printf("case %d seed %d: %s | %dx%d cfa %d origin %d,%d white %d rot %d workers %d gains %dx%d sharp %d iso %d dng %d scene %d weights %g %g %g\n",
                   k, seed, d.c_str(), s.w, s.h, s.cfa, s.ox, s.oy, s.white, s.rotation, s.workers, s.cols, s.rows, s.selector, s.iso, s.dng, scene, s.weights[0], s.weights[1], s.weights[2]);
    }
    printf("%d photos (%ld sharpened, %ld with a DNG plane, %ld turned sideways, %ld declined as before): %ld different\n%s\n",
           cases, sharpened, planes, quarter, declined, failures, failures ? "DIFFERENT" : "MONORUNS491_EXACT");
    return failures ? 1 : 0;
}
