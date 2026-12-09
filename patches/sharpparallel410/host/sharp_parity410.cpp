// SHARPPAR410 parity: the banded Sharp kernel (m9sharp410.inc, compiled into libm9color) must give
// every output sample and every statistic of the M9SHARPNESSMENU1A single-thread kernel
// (m9_sharpness.cpp, the source of the accepted libm9sharpness binary).
//
// Build:  c++ -std=c++17 -O3 -ffp-contract=off -fno-fast-math -pthread
//             -I<tree>/app/src/main/cpp sharp_parity410.cpp -o sharp_parity410
// Run:    ./sharp_parity410 [--bench N]
//
// Cases: nine colour fixtures for all 13 ISO slots x 5 levels at 1, 3 and 8 workers; frame sizes
// around the 18-pixel border and the 64-row band; invalid arguments; and photograph-like
// 12.5 MP and 50 MP frames at four slot/level pairs.
#define M9_SHARP_HOST
#define M9SHARP410_HOST
#include "m9_sharpness.cpp"
#include "m9sharp410.inc"

#include <cstdio>
#include <cstring>
#include <random>
#include <string>
#include <tuple>
#include <utility>

static int checks = 0, failures = 0;

static bool same(const std::vector<uint16_t>& img, int w, int h, int slot, int level, int workers,
        const char* label, double* statsOut = nullptr) {
    std::vector<uint16_t> a = img, b = img;
    double so[7] = {}, sn[10] = {};
    const int ro = m9_sharp_rgb(a.data(), w, h, slot, level, so);
    const int rn = m9_sharp410_rgb(b.data(), w, h, slot, level, workers, sn);
    bool ok = ro == rn && a == b && std::memcmp(so, sn, 4 * sizeof(double)) == 0;
    if (ok && ro == 0 && level != 0 && w > 36 && h > 36) ok = so[6] == 18 && sn[6] == 18 && sn[7] >= 1;
    ++checks;
    if (!ok) {
        ++failures;
        size_t diff = 0;
        for (size_t i = 0; i < a.size(); ++i) diff += a[i] != b[i];
        std::printf("MISMATCH %s %dx%d slot %d level %d workers %d: rc %d/%d, %zu samples differ, "
                    "stats %.0f/%.0f %.0f/%.0f %.0f/%.0f %.0f/%.0f\n", label, w, h, slot, level, workers,
                    ro, rn, diff, so[0], sn[0], so[1], sn[1], so[2], sn[2], so[3], sn[3]);
    }
    if (statsOut) std::memcpy(statsOut, sn, sizeof(sn));
    return ok;
}

static std::vector<uint16_t> fixture(const std::string& name, int w, int h, std::mt19937& rng) {
    std::vector<uint16_t> img(size_t(w) * h * 3);
    std::uniform_int_distribution<int> any(0, 65535), lum(500, 20000);
    auto ratio = [&](double r, double g, double b) {
        for (size_t i = 0; i < img.size(); i += 3) {
            const int l = lum(rng);
            img[i] = uint16_t(std::min(65535.0, l * r));
            img[i + 1] = uint16_t(std::min(65535.0, l * g));
            img[i + 2] = uint16_t(std::min(65535.0, l * b));
        }
    };
    if (name == "random_colour") for (auto& v : img) v = uint16_t(any(rng));
    else if (name == "neutral_noise") for (size_t i = 0; i < img.size(); i += 3) img[i] = img[i + 1] = img[i + 2] = uint16_t(any(rng));
    else if (name == "black") std::fill(img.begin(), img.end(), 0);
    else if (name == "flat") std::fill(img.begin(), img.end(), 16000);
    else if (name == "white") std::fill(img.begin(), img.end(), 65535);
    else if (name == "skin_warm") ratio(1.7, 1.0, 0.65);
    else if (name == "blue") ratio(0.5, 1.0, 2.7);
    else if (name == "leaf") ratio(0.4, 1.0, 0.25);
    else if (name == "edge")
        for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x)
            for (int c = 0; c < 3; ++c) img[3 * (size_t(y) * w + x) + c] = x < w / 2 ? 12000 : 45000;
    return img;
}

// Smooth shading, a checkerboard of edges, fine texture, noise, a clipped highlight and a dark band.
static std::vector<uint16_t> scene(int w, int h, unsigned seed) {
    std::mt19937 rng(seed);
    std::uniform_int_distribution<int> noise(0, 1399);
    std::vector<uint16_t> img(size_t(w) * h * 3);
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        int base = 6000 + ((x / (w / 24) + y / (h / 18)) % 2) * 9000 + (x * 7 + y * 3) % 2500 + noise(rng);
        base += (x * 20000 / w + y * 12000 / h) / 2;
        if (y < h / 9) base /= 20;
        const size_t p = (size_t(y) * w + x) * 3;
        img[p] = uint16_t(std::min(65535, base * (10 + x * 6 / w) / 10));
        img[p + 1] = uint16_t(std::min(65535, base));
        img[p + 2] = uint16_t(std::min(65535, base * (10 + y * 6 / h) / 10));
        const long dx = x - w * 7L / 10, dy = y - h * 3L / 10, r = h / 20;
        if (dx * dx + dy * dy < r * r) img[p] = img[p + 1] = img[p + 2] = 64000;
    }
    return img;
}

int main(int argc, char** argv) {
    const int bench = argc == 3 && std::string(argv[1]) == "--bench" ? std::atoi(argv[2]) : 0;
    std::mt19937 rng(410);
    for (const char* name : {"random_colour", "neutral_noise", "black", "flat", "white", "skin_warm", "blue", "leaf", "edge"}) {
        const auto img = fixture(name, 91, 83, rng);
        for (int slot = 0; slot < 13; ++slot)
            for (int level = 0; level < 5; ++level)
                for (int workers : {1, 3, 8}) same(img, 91, 83, slot, level, workers, name);
    }
    std::printf("fixtures: %d checks\n", checks);
    for (int h : {1, 36, 37, 38, 39, 40, 81, 82, 100, 101, 102, 147, 166})
        for (int w : {1, 36, 37, 38, 91, 200}) {
            const auto img = fixture("random_colour", w, h, rng);
            for (int workers : {1, 2, 8, 16}) same(img, w, h, 10, 3, workers, "edges");
        }
    std::printf("frame edges: %d checks\n", checks);
    {
        const auto img = fixture("random_colour", 50, 50, rng);
        for (auto [slot, level, workers] : {std::tuple{-1, 1, 8}, {13, 1, 8}, {0, -1, 8}, {0, 5, 8}, {0, 1, 0}}) {
            auto b = img;
            double sn[10];
            const int rc = m9_sharp410_rgb(b.data(), 50, 50, slot, level, workers, sn);
            ++checks;
            if (rc != -1 || b != img) { ++failures; std::printf("MISMATCH invalid %d %d %d\n", slot, level, workers); }
        }
        auto b = img;
        ++checks;
        if (m9_sharp410_rgb(b.data(), 50, 50, 0, 1, 8, nullptr) != -1 || b != img) { ++failures; std::printf("MISMATCH null stats\n"); }
    }
    std::printf("invalid arguments: %d checks\n", checks);
    for (auto [w, h] : {std::pair{4096, 3072}, std::pair{8192, 6144}}) {
        const auto img = scene(w, h, unsigned(w));
        for (auto [slot, level] : {std::pair{8, 2}, std::pair{10, 3}, std::pair{12, 4}, std::pair{0, 1}}) {
            double s[10];
            const bool ok = same(img, w, h, slot, level, 8, "scene", s);
            std::printf("%dx%d slot %d level %d: %s; considered %.0f changed %.0f limited %.0f max %.0f, "
                        "%.0f workers, %.0f bands\n", w, h, slot, level, ok ? "identical" : "DIFFERENT",
                        s[0], s[1], s[2], s[3], s[7], s[8]);
            std::fflush(stdout);
        }
        for (int run = 0; run < bench; ++run) {
            auto a = img, b = img;
            double so[7], sn[10];
            const auto t0 = std::chrono::steady_clock::now();
            m9_sharp_rgb(a.data(), w, h, 10, 2, so);
            const auto t1 = std::chrono::steady_clock::now();
            m9_sharp410_rgb(b.data(), w, h, 10, 2, 8, sn);
            const auto t2 = std::chrono::steady_clock::now();
            std::printf("%dx%d time: single thread %.0f ms, 8 workers %.0f ms\n", w, h,
                        std::chrono::duration<double, std::milli>(t1 - t0).count(),
                        std::chrono::duration<double, std::milli>(t2 - t1).count());
            std::fflush(stdout);
        }
    }
    std::printf("%s: %d checks, %d mismatches\n", failures ? "FAIL" : "PASS", checks, failures);
    return failures ? 1 : 0;
}
