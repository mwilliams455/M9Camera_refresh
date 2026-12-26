// M10RSKINLOOK506: the native step (m10rSkinLook506.h, .cpp) against its definition, written out in double precision.
//   exact506 step N SEED   random settings: at most one code apart, and every way in gives the same codes
//   exact506 time          how long 50 MP takes, for people to read
// The photo's route is compared by patches/onepass496/host/exact496.cpp built with -DM10R_SKIN506.
#include <jni.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <type_traits>
#include <vector>
#include "m10rSkinLook506.h"

extern "C" jboolean Java_com_particlesdevs_photoncamera_m10r_M10RSkinLook506_nativeApply(JNIEnv*, jclass, jshortArray, jint, jfloatArray);

namespace {
using namespace m10r_skin506;
struct Random {
    uint64_t s;
    uint32_t next() {
        uint64_t z = (s += 0x9E3779B97F4A7C15ull);
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        return uint32_t((z ^ (z >> 31)) >> 32);
    }
    int below(int n) { return int(next() % uint32_t(n)); }
    double between(double a, double b) { return a + (b - a) * (next() / 4294967296.0); }
};
[[noreturn]] void failed(const char* what, long i) { std::printf("DIFFERENT: %s, case %ld\n", what, i); std::exit(1); }

struct Array { jsize count; void* data; };
Array& at(jobject o) { return *reinterpret_cast<Array*>(o); }
struct Jni {
    JNIEnv env{};
    std::remove_const_t<std::remove_pointer_t<decltype(env.functions)>> t{};
    Jni() {
        env.functions = &t;
        t.GetArrayLength = [](JNIEnv*, jarray a) { return at(a).count; };
        t.ExceptionCheck = [](JNIEnv*) -> jboolean { return false; };
        t.GetPrimitiveArrayCritical = [](JNIEnv*, jarray a, jboolean*) { return at(a).data; };
        t.ReleasePrimitiveArrayCritical = [](JNIEnv*, jarray, void*, jint) {};
        t.GetFloatArrayRegion = [](JNIEnv*, jfloatArray a, jsize from, jsize n, jfloat* to) {
            if (from < 0 || n < 0 || from > at(a).count - n) failed("read outside a Java array", 0);
            std::copy_n(static_cast<jfloat*>(at(a).data) + from, n, to);
        };
    }
} jni;
bool apply(std::vector<uint16_t>& rgb, jint pixels, std::vector<float>& pack) {
    Array a{jsize(rgb.size()), rgb.data()}, p{jsize(pack.size()), pack.data()};
    return Java_com_particlesdevs_photoncamera_m10r_M10RSkinLook506_nativeApply(&jni.env, nullptr,
            reinterpret_cast<jshortArray>(&a), pixels, reinterpret_cast<jfloatArray>(&p));
}

// A matrix from RAW codes to balanced sensor values, and changes as smooth as the measured ones. Entry (22, 22) is zero.
std::vector<float> settings(Random& r, double& size) {
    std::vector<float> pack(SIZE);
    const double inverse = r.between(1, 5);
    for (int e = 0; e < 9; ++e) pack[size_t(e)] = float((e % 4 == 0 ? r.between(.8, 2.4) : r.between(-.4, .4)) * inverse / 65535);
    size = 65535 / inverse * r.between(0, .5);
    double wave[6];
    for (double& w : wave) w = r.between(-.2, .2);
    for (int d = 0; d < N; ++d) for (int c = 0; c < N; ++c) for (int k = 0; k < 3; ++k) {
        const double x = c - 22, y = d - 22;
        pack[size_t(HEAD + (d * N + c) * 4 + k)] = float(size * std::sin(wave[k] * x + wave[k + 3] * y) * (1 - std::exp(-(x * x + y * y) / 40)));
    }
    return pack;
}
double smooth(double t) { t = std::max(0.0, std::min(1.0, t)); return t * t * (3 - 2 * t); }
void define(const std::vector<float>& pack, const uint16_t* in, double* out) {
    double v[3];
    for (int k = 0; k < 3; ++k)
        v[k] = std::max(0.0, double(pack[size_t(3 * k)]) * in[0] + double(pack[size_t(3 * k + 1)]) * in[1] + double(pack[size_t(3 * k + 2)]) * in[2]);
    const double sum = v[0] + v[1] + v[2];
    const double weight = sum <= 0 ? 0 : (1 - smooth((v[1] - .80) / .17)) * smooth((v[1] - .0005) / .0025);
    for (int k = 0; k < 3; ++k) out[k] = in[k];
    if (!(weight > 0)) return;
    const double x = v[0] / sum * 66, y = v[2] / sum * 66;
    const int c = std::min(int(x), 65), d = std::min(int(y), 65);
    for (int k = 0; k < 3; ++k) {
        const auto entry = [&](int row, int column) { return double(pack[size_t(HEAD + (row * N + column) * 4 + k)]); };
        const double fx = x - c, fy = y - d;
        const double change = (1 - fy) * ((1 - fx) * entry(d, c) + fx * entry(d, c + 1)) + fy * ((1 - fx) * entry(d + 1, c) + fx * entry(d + 1, c + 1));
        out[k] = std::max(0.0, std::min(65535.0, in[k] + weight * sum * change));
    }
}

int stepCases(long count, uint64_t seed) {
    long pixels = 0, moved = 0; double worst = 0;
    for (long i = 0; i < count; ++i) {
        Random r{seed * 1000003 + uint64_t(i)};
        double size;
        std::vector<float> pack = settings(r, size);
        // Now and then long enough for several threads.
        const int n = i % 20 == 19 ? 65536 * (1 + r.below(4)) + r.below(3) * 65535 + 1 : 1 + r.below(3000), kind = r.below(4);
        std::vector<uint16_t> was(size_t(n) * 3);
        for (int k = 0; k < n; ++k) for (int c = 0; c < 3; ++c)
            was[size_t(3 * k + c)] = uint16_t(kind == 0 ? r.next() : kind == 1 ? r.next() >> (16 + r.below(16)) : kind == 2 ? 65535 - r.below(3000) : 9000 + r.below(9000));
        std::vector<uint16_t> now = was;
        const Look look(pack.data());
        look.triplets(now.data(), n);
        for (int k = 0; k < n; ++k) {
            double wanted[3];
            define(pack, &was[size_t(3 * k)], wanted);
            for (int c = 0; c < 3; ++c) {
                const double off = std::fabs(now[size_t(3 * k + c)] - wanted[c]);
                worst = std::max(worst, off);
                // Where green is a small difference of large numbers, single precision moves the fade a little.
                if (off > .6 + 2e-4 * std::fabs(wanted[c] - was[size_t(3 * k + c)])) failed("further from the definition than rounding", i);
                moved += now[size_t(3 * k + c)] != was[size_t(3 * k + c)];
            }
        }
        // Alone, in short runs, and through Java's way in.
        for (int k = 0; k < std::min(n, 40); ++k) {
            const size_t p = size_t(r.below(n)) * 3;
            int32_t one[3] = {was[p], was[p + 1], was[p + 2]};
            look.run(&one[0], &one[1], &one[2], 1);
            for (size_t c = 0; c < 3; ++c) if (one[c] != now[p + c]) failed("a pixel alone", i);
        }
        std::vector<uint16_t> java = was;
        java.push_back(77); // Not a whole pixel, and not asked for.
        if (!apply(java, n, pack)) failed("refused", i);
        if (java.back() != 77 || !std::equal(now.begin(), now.end(), java.begin())) failed("Java's way in", i);
        if (n > 1) {
            java = was;
            if (!apply(java, n - 1, pack)) failed("refused fewer pixels", i);
            if (!std::equal(was.end() - 3, was.end(), java.end() - 3)) failed("changed a pixel that was not asked for", i);
        }
        java = was;
        std::vector<float> small(pack.begin(), pack.end() - 1);
        if (apply(java, n, small) || apply(java, n + 1, pack) || apply(java, 0, pack) || java != was) failed("took an unfit call", i);
        // Without a change in the table nothing moves, and black and white stay.
        for (size_t e = HEAD; e < pack.size(); ++e) pack[e] = 0;
        Look(pack.data()).triplets(java.data(), n);
        if (java != was) failed("moved without a change", i);
        pixels += n;
    }
    if (moved < pixels / 10) failed("hardly anything moved", 0);
    std::printf("step: %ld pixels within %.3f codes of the definition, the same by every way in; %.0f%% of the codes moved\n",
                pixels, worst, 100.0 * moved / (3.0 * pixels));
    return 0;
}

int timeOnce() {
    Random r{7};
    double size;
    std::vector<float> pack = settings(r, size);
    std::vector<uint16_t> rgb(size_t(8192) * 256 * 3);
    for (uint16_t& v : rgb) v = uint16_t(4000 + r.below(20000));
    const Look look(pack.data());
    double best = 1e9;
    for (int k = 0; k < 7; ++k) {
        std::vector<uint16_t> own = rgb;
        const auto from = std::chrono::steady_clock::now();
        look.triplets(own.data(), 8192 * 256);
        best = std::min(best, std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - from).count());
    }
    std::printf("time: %.0f ms of processor time for 50 MP\n", best * 24);
    return 0;
}
}  // namespace

int main(int argc, char** argv) {
    if (argc == 2 && std::string(argv[1]) == "time") return timeOnce();
    if (argc != 4 || std::string(argv[1]) != "step") return 2;
    return stepCases(std::atol(argv[2]), uint64_t(std::atoll(argv[3])));
}
