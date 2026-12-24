// RAWSAVE499 host check: the DNG made around the sensor data, with the data put back, is byte for
// byte the DNG the writer makes in one piece, for the metadata of M9, M10-R and Monochrom photographs.
// Cases the short way must leave alone are refused, and refusing them changes nothing.
//   around499 CASES [speed]
#include "dngCreator.cpp"
#include <chrono>
#include <memory>
#include <random>
#include <sys/resource.h>

static double now() { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static int fail(const char* what, unsigned seed) { printf("FAILED %s, case %u\n", what, seed); return 1; }

static void describe(DngCreator& c, std::mt19937& g, int w, int h) {
    auto f = [&] { return (int(g() % 20001) - 10000) / 10000.0; };
    auto matrix = [&](double* m) { for (int i = 0; i < 9; i++) m[i] = f(); };
    double m[9];
    auto some = [&] { return g() % 4 != 0; };
    const unsigned short black[4] = {static_cast<unsigned short>(g() % 1000), 64, 65, 66};
    c.setBitsPerSample(16); c.setCompression(false); c.setBlackLevel(black);
    c.setWhiteLevel(g() % 2 ? 65535.0 : 1023.0);
    matrix(m); c.setColorMatrix1(m);
    if (some()) { matrix(m); c.setColorMatrix2(m); }
    if (some()) { matrix(m); c.setForwardMatrix1(m); }
    if (some()) { matrix(m); c.setForwardMatrix2(m); }
    if (some()) { matrix(m); c.setCameraCalibration1(m); c.setCameraCalibration2(m); }
    const double neutral[3] = {0.3 + (g() % 700) / 1000.0, 1.0, 0.3 + (g() % 700) / 1000.0};
    if (some()) c.setAsShotNeutral(neutral); else c.setAsShotWhiteXY(0.3457, 0.3585);
    c.setCalibrationIlluminant1(17); c.setCalibrationIlluminant2(g() % 3 ? 21 : 0);
    // Text of any length leaves the next field, and the samples, at odd places before padding.
    c.setUniqueCameraModel(std::string(3 + g() % 40, 'm'));
    c.setDescription(std::string(3 + g() % 900, 'd'));
    if (some()) c.setSoftware(std::string(3 + g() % 30, 's'));
    c.setIso(static_cast<unsigned short>(50 + g() % 6000)); c.setExposureTime(1.0 / (1 + g() % 4000));
    if (some()) c.setBaselineExposure((g() % 400) / 100.0 - 0.5);
    if (some()) c.setIso(static_cast<unsigned short>(50 + g() % 6000));  // The value set last counts.
    c.setAperture(1.63); c.setFocalLength(8.7);
    c.setMake("Maker"); c.setModel(std::string(3 + g() % 9, 'M'));
    c.setDateTime("2026:12:24 12:00:00");
    const double noise[8] = {2.1e-4, 1.9e-6, 1.6e-4, 1.5e-6, 1.7e-4, 1.6e-6, 2.3e-4, 2.2e-6};
    if (some()) c.setNoiseProfile(noise, g() % 2 ? 8 : 6);
    c.setOrientation(g() % 2 ? 6 : 1);
    c.setCFAPattern(int(g() % 4));
    if (some()) {
        const int gw = 2 + g() % 30, gh = 2 + g() % 20;
        std::vector<float> gain(size_t(gw) * gh * 4);
        for (auto& v : gain) v = 1.0f + (g() % 3000) / 1000.0f;
        c.setGainMap(gain.data(), 0, 0, w, h, gw, gh);
    }
}

static int compare(unsigned seed) {
    std::mt19937 g(seed);
    const int w = 2 * (1 + g() % 60), h = seed % 5 ? 1 + int(g() % 50) : 2 * (1 + int(g() % 25));
    std::vector<uint16_t> raw(size_t(w) * h);
    for (auto& v : raw) v = uint16_t(g());
    const std::vector<uint16_t> original = raw;
    DngCreator whole, parts;
    std::mt19937 a(seed ^ 0x5a5a), b(seed ^ 0x5a5a);
    describe(whole, a, w, h); describe(parts, b, w, h);
    size_t n = 0, m = 0;
    std::unique_ptr<uint8_t, void (*)(void*)> file(static_cast<uint8_t*>(whole.createDng(raw.data(), w, h, n)), free);
    std::unique_ptr<uint8_t, void (*)(void*)> around(static_cast<uint8_t*>(parts.createDng(raw.data(), w, h, m, true)), free);
    if (!file || !around) return fail("no file", seed);
    const size_t strip = parts.metadata.strip_offset + 8, bytes = raw.size() * 2;
    if (parts.metadata.strip_offset != whole.metadata.strip_offset) return fail("place of the samples", seed);
    if (strip > m || n != m + bytes) return fail("size", seed);
    std::vector<uint8_t> joined(around.get(), around.get() + strip);
    joined.insert(joined.end(), reinterpret_cast<const uint8_t*>(raw.data()), reinterpret_cast<const uint8_t*>(raw.data()) + bytes);
    joined.insert(joined.end(), around.get() + strip, around.get() + m);
    if (memcmp(joined.data(), file.get(), n)) return fail("bytes", seed);
    if (raw != original) return fail("the samples changed", seed);
    return 0;
}

static int refusals(unsigned seed) {
    for (int kind = 0; kind < 4; kind++) {
        std::mt19937 g(seed);
        const int w = 32, h = 24;
        std::vector<uint16_t> raw(w * h, 700), again = raw;
        DngCreator asked, fresh;
        for (DngCreator* c : {&asked, &fresh}) {
            std::mt19937 d(seed);
            describe(*c, d, w, h);
            if (kind == 0) c->setCompression(true);
            if (kind == 1) c->setBitsPerSample(10);
            if (kind == 2) c->setBinning(true);
        }
        size_t n = 0, m = 0, x = 7;
        if (asked.createDng(raw.data(), kind == 3 ? 0 : w, h, x, true)) return fail("not refused", kind);
        if (x != 7) return fail("size of a refused file", kind);
        std::unique_ptr<uint8_t, void (*)(void*)> after(static_cast<uint8_t*>(asked.createDng(raw.data(), w, h, n)), free);
        std::unique_ptr<uint8_t, void (*)(void*)> plain(static_cast<uint8_t*>(fresh.createDng(again.data(), w, h, m)), free);
        if (!after || !plain || n != m || memcmp(after.get(), plain.get(), n)) return fail("refusal changed the file", kind);
    }
    return 0;
}

int main(int argc, char** argv) {
    const unsigned cases = argc > 1 ? strtoul(argv[1], nullptr, 10) : 2000;
    for (unsigned i = 0; i < cases; i++) if (compare(i)) return 1;
    for (unsigned i = 0; i < 20; i++) if (refusals(i)) return 1;
    printf("DNG around its samples: %u files the same, refusals checked\n", cases);
    if (argc > 2) {
        const int w = 8192, h = 6144;
        std::vector<uint16_t> raw(size_t(w) * h, 512);
        for (int way = 0; way < 2; way++) {
            struct rusage before, after;
            DngCreator c; std::mt19937 g(1); describe(c, g, w, h);
            getrusage(RUSAGE_SELF, &before);
            size_t n = 0; const double t = now();
            void* p = c.createDng(raw.data(), w, h, n, way == 0);
            const double ms = now() - t;
            getrusage(RUSAGE_SELF, &after);
            printf("%s: %.1f ms, %zu bytes, %ld MB more memory\n", way ? "whole file" : "around", ms, n, (after.ru_maxrss - before.ru_maxrss) / 1024);
            free(p);
        }
    }
    return 0;
}
