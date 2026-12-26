// M9BESIDE509 exactness check. Usage: beside509 [--rounds N] [--seed N] [--no-memory] [--reference-workers N] | --time RAWFILE W H STRIPMS FEEDMS
// The photo goes through the app's own JNI functions twice: the RAW noise filter, AMaZE, the edge and the
// quiet-chroma step one after the other on the processor, and then all of them at once behind the GPU. Every
// sample and every count must be the same.
//  - The stand-in for the GPU answers late, breaks off or returns nonsense in some rounds, and gives each
//    strip its own memory, freed the moment the app has said it is done with it (for the sanitizers).
//  - What the app wrote for the GPU to read is checked against the RAW and the noise planes.
//  - The totals of the last step are compared, strip by strip, with that step done on one thread.
//  - The quiet-chroma bands also run by themselves, with nonsense in every row they have not said they need.
//  - When memory runs out at any allocation, the photo is right or the call has failed.
// Built with -DREAL_GPU it uses the OpenGL ES filter itself (Mesa's software GPU on a computer).
#include "m9color_jni.cpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <map>
#include <new>

static std::atomic<long> allocationsLeft{-1};    // negative: no limit
#ifndef NO_MEMORY_TEST
void* operator new(size_t size) {
    if (allocationsLeft.load() >= 0 && allocationsLeft.fetch_sub(1) <= 0) throw std::bad_alloc();
    if (void* p = std::malloc(size ? size : 1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, size_t) noexcept { std::free(p); }
#endif

using Clock = std::chrono::steady_clock;
static double msSince(Clock::time_point t) { return std::chrono::duration<double, std::milli>(Clock::now() - t).count(); }
static uint64_t state = 509;
static uint64_t next() { state ^= state << 13; state ^= state >> 7; state ^= state << 17; return state; }
static double unit() { return double(next() >> 11) * 0x1p-53; }
static int pick(int n) { return int(next() % uint64_t(n)); }
static int failures = 0;
#define CHECK(ok, ...) do { if (!(ok)) { ++failures; std::printf("FAILED: "); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)

// The few JNI calls these two functions make.
struct Array { const char* kind; void* data; jsize size; };
static JNIEnv* fakeEnv() {
    static JNINativeInterface_ table{};
    static JNIEnv env{&table};
    table.GetArrayLength = [](JNIEnv*, jarray a) -> jsize { return reinterpret_cast<Array*>(a)->size; };
    table.GetDirectBufferAddress = [](JNIEnv*, jobject a) -> void* { return reinterpret_cast<Array*>(a)->data; };
    table.GetDirectBufferCapacity = [](JNIEnv*, jobject a) -> jlong { return reinterpret_cast<Array*>(a)->size; };
    table.GetShortArrayElements = [](JNIEnv*, jshortArray a, jboolean*) -> jshort* {
        return static_cast<jshort*>(reinterpret_cast<Array*>(a)->data); };
    table.ReleaseShortArrayElements = [](JNIEnv*, jshortArray, jshort*, jint) {};
    table.GetDoubleArrayElements = [](JNIEnv*, jdoubleArray a, jboolean*) -> jdouble* {
        return static_cast<jdouble*>(reinterpret_cast<Array*>(a)->data); };
    table.ReleaseDoubleArrayElements = [](JNIEnv*, jdoubleArray, jdouble*, jint) {};
    table.ExceptionCheck = [](JNIEnv*) -> jboolean { return JNI_FALSE; };
    table.GetFloatArrayRegion = [](JNIEnv*, jfloatArray a, jsize from, jsize n, jfloat* to) {
        std::memcpy(to, static_cast<jfloat*>(reinterpret_cast<Array*>(a)->data) + from, size_t(n) * sizeof(jfloat)); };
    table.GetDoubleArrayRegion = [](JNIEnv*, jdoubleArray a, jsize from, jsize n, jdouble* to) {
        std::memcpy(to, static_cast<jdouble*>(reinterpret_cast<Array*>(a)->data) + from, size_t(n) * sizeof(jdouble)); };
    table.SetDoubleArrayRegion = [](JNIEnv*, jdoubleArray a, jsize from, jsize n, const jdouble* v) {
        if (from + n > reinterpret_cast<Array*>(a)->size) std::abort();
        std::memcpy(static_cast<jdouble*>(reinterpret_cast<Array*>(a)->data) + from, v, size_t(n) * sizeof(jdouble)); };
    return &env;
}
extern "C" int trial_variance_parallel(const uint16_t*, int, int, int, int, const float*, int, const double*, const double*, int, int, double,
                                       float*, uint8_t*, int);
extern "C" JNIEXPORT jint JNICALL Java_com_particlesdevs_photoncamera_m9_render_M9NoiseCancel1B_applyNative(
        JNIEnv*, jclass, jobject, jint, jint, jdoubleArray, jdoubleArray, jint, jint, jdouble, jdoubleArray);

#ifndef REAL_GPU
struct GpuStrips492 {
    void* context;
    int (*planes)(void*, int, int, int, const float**, const uint8_t**);
    int (*finish)(void*, int, int, int, const float*, double*);
    int (*ahead)(void*, int, int, int, uint16_t*, float*);
    int (*begin)(void*, int, int, int, const float*);
    int (*settle)(void*, int, double*);
};
static struct { int stripRows = 64, failAt = -1, spoilAt = -1, delayUs = 0, kind = 0; double stripMs = 0, feedMs = 0;
                const std::vector<float>* ready = nullptr; bool worst = false; } gpu;
extern "C" void phase_noise_gpu492_rows(const uint16_t*, const float*, const uint8_t*, int, int, int, const float*, int, int, int, uint16_t*, float*, double*);
// The filter's weighted mean for one pixel, from phase_noise(), with what the GPU was given to read.
// (Not watched by the thread sanitizer, for speed: the caller has just read every one of these values.)
__attribute__((no_sanitize("thread")))
static double mean(const uint16_t* raw, const float* noise, int w, int y, int x) {
    #define at(yy, xx) (size_t(yy) * w + (xx))
    double sum = raw[at(y, x)], weights = 1;
    for (int dy = -4; dy <= 4; dy += 2) for (int dx = -4; dx <= 4; dx += 2) {
        if ((!dy && !dx) || noise[at(y + dy, x + dx)] < 0) continue;
        double distance = 0; int count = 0;
        for (int py = -2; py <= 2; py += 2) for (int px = -2; px <= 2; px += 2) {
            const double v = double(noise[at(y + py, x + px)]) + noise[at(y + dy + py, x + dx + px)];
            if (!(v > 0)) continue;
            const double d = double(raw[at(y + py, x + px)]) - raw[at(y + dy + py, x + dx + px)];
            distance += d * d / v; ++count;
        }
        if (count < 7) continue;
        const double excess = distance / count - 1., weight = std::exp(excess > 0 ? -2. * excess : 0.);
        sum += weight * raw[at(y + dy, x + dx)]; weights += weight;
    }
    #undef at
    return sum / weights;
}
extern "C" int phase_noise_gpu492(const uint16_t* raw, int w, int h, const GpuStrips492* strips, double* g) {
    std::fill(g, g + 20, 0.);
    if (gpu.kind == 1) return int(g[0] = -2);                     // no usable GPU at all
    const int rows = gpu.stripRows, count = (h + rows - 1) / rows;
    struct Memory { std::unique_ptr<uint16_t[]> samples; std::unique_ptr<float[]> noise, answer; Clock::time_point due;
                    const float* variance = nullptr; const uint8_t* cut = nullptr; };
    std::map<int, Memory> held;
    std::vector<uint16_t> alone(gpu.ready ? 0 : size_t(w) * h); std::vector<float> line(size_t(w) * 2);
    const auto top = [&](int s) { return std::max(0, s * rows - 6); };
    const auto end = [&](int s) { return std::min(h, std::min(h, (s + 1) * rows) + 6); };
    double acc[6] = {};
    int asked = 0, begun = 0, settled = 0, failure = 0;
    Clock::time_point busyUntil = Clock::now();
    const auto ask = [&](int s) {
        Memory& m = held[s];
        const size_t n = size_t(end(s) - top(s)) * w;
        m.samples.reset(new uint16_t[n]); m.noise.reset(new float[n]);
        if (strips->ahead(strips->context, s, top(s), end(s), m.samples.get(), m.noise.get())) return false;
        asked = s + 1;
        return true;
    };
    const auto begin = [&](int s) {
        const int y0 = s * rows, n = std::min(rows, h - y0);
        if (gpu.stripMs > 0) std::this_thread::sleep_until(held[s].due);
        if (gpu.delayUs) std::this_thread::sleep_for(std::chrono::microseconds(pick(gpu.delayUs)));
        const float* values = gpu.ready ? gpu.ready->data() + size_t(y0) * w * 2 : held[s].answer.get();
        if (strips->begin(strips->context, s, y0, n, values)) return false;
        begun = s + 1;
        return true;
    };
    const auto settle = [&]() {
        const int s = settled++, y0 = s * rows, n = std::min(rows, h - y0);
        double said[6] = {}, want[6] = {};
        const bool good = strips->settle(strips->context, s, said) == 0;
        if (good && !gpu.ready) {
            phase_noise_gpu492_rows(raw, held[s].variance, held[s].cut, top(s), w, h, held[s].answer.get(), y0, y0, y0 + n, alone.data(), line.data(), want);
            CHECK(std::equal(said, said + 6, want), "totals of the strip from row %d", y0);
        }
        for (int i = 0; i < 6; ++i) acc[i] = i < 3 ? acc[i] + said[i] : std::max(acc[i], said[i]);
        held[s].answer.reset();
        return good;
    };
    try {
        if (!ask(0)) failure = -7;
        for (int s = 0; s < count && !failure; ++s) {
            const int y0 = s * rows, n = std::min(rows, h - y0);
            const float* variance = nullptr; const uint8_t* cut = nullptr;
            if (strips->planes(strips->context, s, top(s), end(s), &variance, &cut)) { failure = -7; break; }
            Memory& m = held[s];
            m.variance = variance; m.cut = cut;
            if (!gpu.ready) for (int y = top(s); y < end(s); ++y) for (int x = 0; x < w; ++x) {
                const size_t i = size_t(y - top(s)) * w + x;
                const float want = cut[i] ? -1e30f : variance[i];
                if (m.samples[i] != raw[size_t(y) * w + x] || m.noise[i] != want) { CHECK(false, "input for the GPU, row %d column %d", y, x); failure = -7; y = h; break; }
            }
            if (s == gpu.failAt) failure = -7;
            if (!failure && s + 1 < count && !ask(s + 1)) failure = -7;
            if (failure) break;
            if (gpu.ready) {
                std::this_thread::sleep_for(std::chrono::microseconds(int(gpu.feedMs * 1000)));
                busyUntil = std::max(busyUntil, Clock::now()) + std::chrono::microseconds(int(gpu.stripMs * 1000));
                m.due = busyUntil;
            } else {
                m.answer.reset(new float[size_t(n) * w * 2]());
                for (int y = y0; y < y0 + n; ++y) for (int x = 6; x < w - 6; ++x) {
                    const int py = y - top(s);
                    float* out = m.answer.get() + (size_t(y - y0) * w + x) * 2;
                    if (y < 6 || y >= h - 6 || !(m.noise[size_t(py) * w + x] > 0)) continue;
                    out[0] = float(mean(m.samples.get(), m.noise.get(), w, py, x) - raw[size_t(y) * w + x]);
                    out[1] = gpu.worst ? .02f : 1e-5f + std::fabs(out[0]) * 1e-6f;
                }
                if (s == gpu.spoilAt) for (int k = 0; k < 40; ++k)
                    m.answer[(size_t(pick(n)) * w + 6 + pick(w - 12)) * 2] = std::numeric_limits<float>::quiet_NaN();
            }
            m.samples.reset(); m.noise.reset();
            if (s > 0 && !begin(s - 1)) failure = -7;
            else if (s > 1 && !settle()) failure = -7;
        }
        if (!failure && !begin(count - 1)) failure = -7;
    } catch (...) { failure = -12; }
    if (failure && asked > 0) {
        const float* v; const uint8_t* k;
        strips->planes(strips->context, asked - 1, top(asked - 1), end(asked - 1), &v, &k);
    }
    while (settled < begun) if (!settle()) failure = failure ? failure : -7;
    if (failure) return int(g[0] = failure);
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

struct Done { std::vector<uint16_t> rgb; double stats[61] = {}, noise[14] = {}; int rc = 0, noiseRc = 0; double ms = 0; bool beside = false; };
/** The two steps as M9ColourTrial1C.apply and M9NoiseCancel1B.apply call them. */
static void render(Shot& s, int engine, int workers, Done& d, bool apart = false) {
    JNIEnv* env = fakeEnv();
    const size_t n = s.raw.size();
    Array norm{"short[]", s.raw.data(), jsize(n)}, sensor{"buffer", s.sensor.data(), jsize(n * 2)}, rgb{"buffer", d.rgb.data(), jsize(n * 6)},
          black{"float[]", s.black, 4}, profile{"double[]", s.profile, 6}, gains{"double[]", s.gains.data(), jsize(s.gains.size())},
          stats{"double[]", d.stats, apart ? 44 : 61}, noise{"double[]", d.noise, 14};
    std::fill(d.stats, d.stats + 61, 0.); std::fill(d.noise, d.noise + 14, 0.);
    const auto t = Clock::now();
    d.rc = Java_com_particlesdevs_photoncamera_m9_render_M9ColourTrial1C_reconstruct(env, nullptr, jshortArray(&norm), jobject(&sensor), jobject(&rgb),
            s.w, s.h, s.cfa, s.originY, jfloatArray(&black), s.white, jdoubleArray(&profile), jdoubleArray(&gains), s.mw, s.mh, s.scale, s.nr, s.nb,
            workers, engine, jdoubleArray(&stats));
    d.beside = !d.rc && d.stats[34] == 1. && d.stats[46] == 1.;
    if (d.beside) std::copy(d.stats + 47, d.stats + 61, d.noise);
    else if (!d.rc) d.noiseRc = Java_com_particlesdevs_photoncamera_m9_render_M9NoiseCancel1B_applyNative(env, nullptr, jobject(&rgb), s.w, s.h,
            jdoubleArray(&profile), jdoubleArray(&gains), s.mw, s.mh, s.scale, jdoubleArray(&noise));
    d.ms = msSince(t);
}
/** Counts and averages; 9 is a time and 12 the number of threads. */
static bool sameCounts(const Done& a, const Done& b) {
    for (int i = 0; i < 4; ++i) if (a.stats[i] != b.stats[i]) return false;
    for (int i = 0; i < 14; ++i) if (i != 9 && i != 12 && a.noise[i] != b.noise[i]) return false;
    return true;
}

extern "C" int m9_noisecancel1b_apply(uint16_t*, int, int, const double*, const double*, int, int, double, double*);
/** The quiet-chroma step band by band, in any order it allows. A row is only filled in once a band has asked for it. */
static int bandsFollow(int rounds) {
    long long changed = 0;
    int bandsRun = 0;
    for (int round = 0; round < rounds; ++round) {
        const int w = round % 3 ? 64 + 2 * pick(400) : 4098 + 2 * pick(200), h = 64 + pick(round % 3 ? 500 : 300);
        const Shot s = shot(w, h, 0);
        const size_t row = size_t(w) * 3;
        std::vector<uint16_t> photo(row * h), whole, follow(row * h);
        for (int y = 0; y < h; ++y) for (size_t x = 0; x < row; ++x)
            photo[y * row + x] = uint16_t(9000 + 8000 * std::sin(x * .004 + y * .02) + 900 * (unit() - .5));
        for (uint16_t& v : follow) v = uint16_t(next());
        whole = photo;
        double want[14], got[14];
        const int rc = m9_noisecancel1b_apply(whole.data(), w, h, s.profile, s.gains.data(), s.mw, s.mh, s.scale, want);
        void* job = m9_noise_job509(follow.data(), w, h, s.profile, s.gains.data(), s.mw, s.mh, s.scale, 1);
        CHECK(!rc && job, "bands of round %d refused", round);
        if (rc || !job) break;
        const int bands = m9_noise_job509_bands(job);
        std::vector<int> open;
        int there = 0;
        for (int band = 0; band < bands || !open.empty();) {
            if (band < bands && (open.empty() || pick(3))) {
                const int needed = m9_noise_job509_rows(job, band);
                if (needed > there) std::copy(photo.begin() + there * row, photo.begin() + needed * row, follow.begin() + there * row);
                there = std::max(there, needed);
                m9_noise_job509_open(job, band);
                open.push_back(band++);
            } else {
                const int i = pick(int(open.size()));
                m9_noise_job509_run(job, 0, open[i]);
                open.erase(open.begin() + i);
                ++bandsRun;
            }
        }
        m9_noise_job509_report(job, 0, 1, got);
        m9_noise_job509_free(job);
        bool same = whole == follow;
        for (int i = 0; i < 14; ++i) same = same && (i == 9 || i == 12 || want[i] == got[i]);
        CHECK(same, "bands that follow, round %d: %d x %d", round, w, h);
        changed += (long long)got[1];
    }
    CHECK(rounds < 3 || changed > 1000, "the quiet-chroma step did nothing");
    return bandsRun;
}

#if !defined(REAL_GPU)
/**
 * The two routes on a saved 50 MP RAW (16-bit samples, black 64, white 1023), with a GPU that needs stripMs for a
 * strip and feedMs of the calling thread to start it.
 */
static int timing(const char* file, int w, int h, double stripMs, double feedMs) {
    Shot s = shot(64, 64, 0);
    s.w = w; s.h = h; s.cfa = 0; s.originY = 0; s.mw = 17; s.mh = 13; s.white = 1023; s.scale = 1.6; s.nr = .55; s.nb = .5;
    s.gains.assign(size_t(s.mw) * s.mh * 4, 1.2);
    for (float& b : s.black) b = 64;
    for (int i = 0; i < 6; ++i) s.profile[i] = i & 1 ? 2e-6 : 4e-4;
    const size_t n = size_t(w) * h;
    s.sensor.resize(n); s.raw.resize(n);
    FILE* f = std::fopen(file, "rb");
    if (!f || std::fread(s.sensor.data(), 2, n, f) != n) return 2;
    std::fclose(f);
    for (size_t i = 0; i < n; ++i) s.raw[i] = uint16_t(std::min(65535., std::max(0., (s.sensor[i] - 64.) / 959.) * 65535. * 1.2 / 1.6));
    const int workers = int(std::thread::hardware_concurrency());
    std::vector<float> variance(n), ready(n * 2); std::vector<uint8_t> cut(n);
    trial_variance_parallel(s.sensor.data(), w, h, 0, 0, s.black, s.white, s.profile, s.gains.data(), s.mw, s.mh, s.scale, variance.data(),
                            cut.data(), workers);
    for (size_t i = 0; i < n; ++i) if (cut[i]) variance[i] = -1e30f;
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 6; y < h - 6; ++y) for (int x = 6; x < w - 6; ++x) if (variance[size_t(y) * w + x] > 0) {
        float* out = ready.data() + (size_t(y) * w + x) * 2;
        out[0] = float(mean(s.raw.data(), variance.data(), w, y, x) - s.raw[size_t(y) * w + x]);
        out[1] = 1e-5f + std::fabs(out[0]) * 1e-6f;
    }
    gpu.ready = &ready; gpu.stripMs = stripMs; gpu.feedMs = feedMs; gpu.stripRows = std::max(16, ((1 << 21) / w) & ~15);
    Done a, b; a.rgb.assign(n * 3, 0); b.rgb.assign(n * 3, 0);
    render(s, 0, workers, a);
    for (int round = 0; round < 6; ++round) {
        render(s, 2, workers, b, round % 2 == 0);
        if (!b.beside) { std::printf("chroma step apart: %.0f ms, of which %.0f for that step\n", b.ms, b.noise[9]); continue; }
        std::printf("all at once:       %.0f ms (filter done at %.0f; thread ms: planes %.0f, finish %.0f, input %.0f, AMaZE %.0f, rounding %.0f, edge %.0f, chroma %.0f)  %s\n",
                b.ms, b.stats[35], b.stats[37], b.stats[38], b.stats[39], b.stats[40], b.stats[41], b.stats[44], b.stats[45],
                a.rgb == b.rgb && sameCounts(a, b) && b.beside ? "same photo" : "DIFFERENT");
    }
    return 0;
}
#endif

int main(int argc, char** argv) {
#if !defined(REAL_GPU)
    if (argc >= 7 && !std::strcmp(argv[1], "--time")) return timing(argv[2], std::atoi(argv[3]), std::atoi(argv[4]), std::atof(argv[5]), std::atof(argv[6]));
#endif
    int rounds = 24, reference = 0; bool memory = true;
    for (int i = 1; i < argc; ++i) {
        if (!std::strcmp(argv[i], "--rounds")) rounds = std::atoi(argv[++i]);
        else if (!std::strcmp(argv[i], "--seed")) state = 509 + 7919ull * std::strtoull(argv[++i], nullptr, 10);
        else if (!std::strcmp(argv[i], "--no-memory")) memory = false;
        else if (!std::strcmp(argv[i], "--reference-workers")) reference = std::atoi(argv[++i]);
    }
    int together = 0, handedBack = 0;
    const int bandsRun = bandsFollow(3 + rounds / 2);
    for (int round = 0; round < rounds; ++round) {
        // 128-pixel multiples as the phone's, odd shapes, and pictures wide enough for the 50 MP noise route.
        const int shape = round % 4;
        const int w = shape == 0 ? 128 * (1 + pick(9)) : shape == 3 ? 4098 + 2 * pick(300) : 64 + 2 * pick(round % 5 == 0 ? 40 : 550);
#ifdef REAL_GPU
        const int tall = 560 + 2 * pick(300);   // the filter itself decides on its strips: 496 rows of a picture this wide
#else
        const int tall = 64 + 2 * pick(70);
#endif
        const int h = shape == 0 ? 128 * (1 + pick(5)) : shape == 3 ? tall : 64 + 2 * pick(round % 5 == 1 ? 40 : 300);
        Shot s = shot(w, h, pick(4));
        const int workers = 1 + pick(8);
        Done a, b; a.rgb.assign(s.raw.size() * 3, 0); b.rgb.assign(a.rgb.size(), 0xABCD);
        bool expected = true;
#ifndef REAL_GPU
        gpu.stripRows = 16 * (1 + pick(20)); gpu.delayUs = pick(3) ? 0 : 3000; gpu.worst = pick(6) == 0;
        const int strips = (h + gpu.stripRows - 1) / gpu.stripRows;
        gpu.kind = round % 13 == 12; gpu.failAt = round % 8 == 6 ? pick(strips) : -1; gpu.spoilAt = round % 8 == 7 ? pick(strips) : -1;
        expected = !gpu.kind && gpu.failAt < 0 && gpu.spoilAt < 0;
#endif
        render(s, 0, reference ? reference : 1 + pick(8), a);
        render(s, 2, workers, b);
        together += b.beside; handedBack += !b.beside;
        size_t differ = 0;
        for (size_t i = 0; i < a.rgb.size(); ++i) differ += a.rgb[i] != b.rgb[i];
        CHECK(!a.rc && !a.noiseRc && !b.rc && !b.noiseRc && !differ && sameCounts(a, b), "round %d: %d x %d, cfa %d, %d workers: codes %d %d, %zu samples, counts %s", round, w, h,
              s.cfa, workers, b.rc, b.noiseRc, differ, sameCounts(a, b) ? "same" : "different");
        CHECK(!expected || b.beside, "round %d: %d x %d went the old way", round, w, h);
        CHECK(a.noise[0] == 1 && (!b.beside || (b.stats[42] >= 1 && b.stats[45] >= 0)), "round %d: report", round);
        if (failures > 8) break;
    }
#if !defined(REAL_GPU) && !defined(NO_MEMORY_TEST)
    int refused = 0, right = 0;
    if (memory) {
        gpu.kind = 0; gpu.failAt = gpu.spoilAt = -1; gpu.delayUs = 0; gpu.stripRows = 48;
        Shot s = shot(4110, 160, 2);
        Done a, b; a.rgb.assign(s.raw.size() * 3, 0); b.rgb.assign(a.rgb.size(), 0);
        render(s, 0, 4, a);
        for (long left = 0;; left += 1 + left / 24) {
            allocationsLeft = left;
            render(s, 2, 4, b);
            const bool enough = allocationsLeft.exchange(-1) > 0;
            const bool failed = b.rc || b.noiseRc;
            refused += failed; right += !failed;
            CHECK(failed || (a.rgb == b.rgb && sameCounts(a, b)), "wrong photo with memory for %ld allocations", left);
            if (enough || failures > 8) break;
        }
    }
    std::printf("M9BESIDE509: %d bands by themselves, %d photos at once, %d handed back to the old route, %d right and %d refused when memory ran out: %s\n", bandsRun, together, handedBack,
                right, refused, failures ? "DIFFERENT" : "all the same");
#else
    (void)memory;
    std::printf("M9BESIDE509: %d bands by themselves, %d photos at once, %d handed back to the old route: %s\n", bandsRun, together, handedBack, failures ? "DIFFERENT" : "all the same");
#endif
    return failures ? 1 : 0;
}
