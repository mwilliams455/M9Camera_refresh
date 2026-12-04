// LARGERAW381 M9 reconstruction driver (AMaZE + phase noise, as M9ColourTrial1C).
// usage: m9_window_harness MODE OUT.bin W H CFA NOISE WORKERS
//   MODE perf    : trial_reconstruct_perf (3.80 and 3.81)
//   MODE release : 3.81 trial_reconstruct_perf_release; the release callback poisons
//                  variance/censored (NaN / 1), so any later read would change the output.
//   MODE jni     : 3.81 as M9ColourTrial1C's JNI calls it: the callback frees both planes.
// Integer-generated frame, identical bytes on every host. Prints timings and VmHWM.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <limits>
#include <string>
#include <vector>
extern "C" int trial_variance_parallel(const uint16_t*,int,int,int,int,const float*,int,const double*,const double*,int,int,double,float*,uint8_t*,int);
extern "C" int trial_reconstruct_perf(const uint16_t*,const float*,const uint8_t*,int,int,int,double,double,double,uint16_t*,int,double*,double*);
extern "C" int trial_reconstruct_perf_release(const uint16_t*,const float*,const uint8_t*,int,int,int,double,double,double,uint16_t*,int,double*,double*,void(*)(void*),void*) __attribute__((weak));

static uint32_t state = 381;
static uint32_t next() { state ^= state << 13; state ^= state >> 17; state ^= state << 5; return state; }
static long peakKb() {
    std::ifstream status("/proc/self/status");
    for (std::string line; std::getline(status, line);)
        if (line.rfind("VmHWM:", 0) == 0) return std::atol(line.c_str() + 6);
    return -1;
}
struct Planes { std::vector<float>* variance; std::vector<uint8_t>* censored; int calls; };

int main(int argc, char** argv) {
    if (argc != 8) { std::fprintf(stderr, "usage\n"); return 2; }
    const std::string mode = argv[1];
    const char* out = argv[2];
    const int w = std::atoi(argv[3]), h = std::atoi(argv[4]), cfa = std::atoi(argv[5]);
    const bool noise = std::atoi(argv[6]) != 0;
    const int workers = std::atoi(argv[7]);
    const int white = 1023, mw = 17, mh = 13;
    const float black[4] = {64, 64, 64, 64};
    std::vector<double> gains(mw * mh * 4);
    double scale = 0;
    for (int gy = 0; gy < mh; gy++) for (int gx = 0; gx < mw; gx++) {
        const double g = 1 + 1.2 * (((gx - 8) / 8.0) * ((gx - 8) / 8.0) + ((gy - 6) / 6.0) * ((gy - 6) / 6.0));
        const double v[4] = {g * 1.05, g, g, g * 1.08};
        for (int c = 0; c < 4; c++) { gains[(gy * mw + gx) * 4 + c] = v[c]; scale = std::max(scale, v[c]); }
    }
    const double profile[6] = {2e-4, 2e-6, 1.6e-4, 1.5e-6, 2.2e-4, 2.1e-6};
    std::vector<uint16_t> sensor(size_t(w) * h), norm(size_t(w) * h);
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        int s = 250 + (x * 7 + y * 3) % 200;
        if (((x / 256) + (y / 256)) & 1) s += 350;
        if (y < h / 5) s = 1500;
        if (y < h / 5 && (x % 100) < 3) s = 40;
        if (((x / 300) % 3 == 1) && ((y / 230) % 4 == 2)) s = 1500;
        if (y > h - 24 && (x % 11) < 4) s = 1500;          // detail in the last band and tail
        if (y < 24 && (x % 13) < 3) s = 30;                // detail in the reflected top rows
        int n = 0; for (int k = 0; k < 4; k++) n += int(next() % 41) - 20;
        const int level = std::clamp(s + n / 4, 0, 1000);
        sensor[size_t(y) * w + x] = uint16_t(64 + (level * (white - 64)) / 1000);
        norm[size_t(y) * w + x] = uint16_t((uint32_t(level) * 65535u / 1000u) * 10u / 23u);
    }
    std::vector<float> variance(noise ? size_t(w) * h : 0);
    std::vector<uint8_t> censored(noise ? size_t(w) * h : 0);
    if (noise && trial_variance_parallel(sensor.data(), w, h, cfa, 0, black, white, profile, gains.data(), mw, mh, scale,
                                         variance.data(), censored.data(), workers)) return 3;
    std::vector<uint16_t> rgb(size_t(w) * h * 3);
    double stats[4], perf[5];
    int rc;
    Planes planes{&variance, &censored, 0};
    if (mode == "perf") {
        rc = trial_reconstruct_perf(norm.data(), noise ? variance.data() : nullptr, noise ? censored.data() : nullptr,
                                    w, h, cfa, 0.55, 0.62, scale, rgb.data(), workers, stats, perf);
    } else if (mode == "jni") {
        if (!trial_reconstruct_perf_release) { std::fprintf(stderr, "jni needs 3.81\n"); return 6; }
        rc = trial_reconstruct_perf_release(norm.data(), noise ? variance.data() : nullptr, noise ? censored.data() : nullptr,
                w, h, cfa, 0.55, 0.62, scale, rgb.data(), workers, stats, perf, [](void* c) {
                    auto* p = static_cast<Planes*>(c);
                    std::vector<float>().swap(*p->variance);
                    std::vector<uint8_t>().swap(*p->censored);
                }, &planes);
    } else {
        if (!trial_reconstruct_perf_release) { std::fprintf(stderr, "release needs 3.81\n"); return 6; }
        rc = trial_reconstruct_perf_release(norm.data(), noise ? variance.data() : nullptr, noise ? censored.data() : nullptr,
                w, h, cfa, 0.55, 0.62, scale, rgb.data(), workers, stats, perf, [](void* c) {
                    auto* p = static_cast<Planes*>(c);
                    std::fill(p->variance->begin(), p->variance->end(), std::numeric_limits<float>::quiet_NaN());
                    std::fill(p->censored->begin(), p->censored->end(), uint8_t(1));
                    ++p->calls;
                }, &planes);
        if (planes.calls != 1) { std::fprintf(stderr, "release called %d times\n", planes.calls); return 7; }
    }
    if (rc) { std::fprintf(stderr, "reconstruct rc=%d\n", rc); return 4; }
    FILE* f = std::fopen(out, "wb");
    if (!f || std::fwrite(rgb.data(), 2, rgb.size(), f) != rgb.size()) return 5;
    if (std::fwrite(stats, sizeof(double), 4, f) != 4) return 5;
    std::fclose(f);
    std::printf("{\"phaseNoiseMs\":%.1f,\"blendMs\":%.1f,\"convertMs\":%.1f,\"amazeMs\":%.1f,\"quantizeMs\":%.1f,\"peakKb\":%ld}\n",
                perf[0], perf[1], perf[2], perf[3], perf[4], peakKb());
    return 0;
}
