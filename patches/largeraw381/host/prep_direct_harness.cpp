// LARGERAW381 host harness: M10-R RAW preparation from the camera's direct
// RAW16 buffer must equal 3.80's path, which first copied the frame to a
// byte[] (M10RExposureRaw1E.prepare), byte for byte in every output.
//
// usage: harness MODE W H CFA OFFSET STRIDE SHADING SEED OUT
//   MODE copy   : 3.80 route (packed byte[] copy, then Native.prepare)
//   MODE direct : 3.81 route (Native.prepareDirect on the direct buffer)
#include <jni.h>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

extern "C" void Java_com_particlesdevs_photoncamera_m10r_M10RExposureRaw1E_00024Native_prepare(
        JNIEnv*, jclass, jbyteArray, jint, jint, jint, jint, jint, jdoubleArray, jint, jfloatArray, jint, jint,
        jdouble, jint, jshortArray, jdoubleArray, jlongArray, jlongArray, jlongArray);
#ifdef LARGERAW381_DIRECT
extern "C" void Java_com_particlesdevs_photoncamera_m10r_M10RExposureRaw1E_00024Native_prepareDirect(
        JNIEnv*, jclass, jobject, jint, jint, jint, jint, jint, jdoubleArray, jint, jfloatArray, jint, jint,
        jdouble, jint, jshortArray, jdoubleArray, jlongArray, jlongArray, jlongArray);
#endif

namespace {
struct Array { std::vector<uint8_t> bytes; size_t elementSize; };
struct Direct { uint8_t* address; jlong capacity; };
Array* arr(jobject o) { return reinterpret_cast<Array*>(o); }
bool pending = false;
std::string pendingText;
jsize GetArrayLength(JNIEnv*, jarray a) { return jsize(arr(a)->bytes.size() / arr(a)->elementSize); }
template<class T> void getRegion(jobject a, jsize start, jsize len, T* buf) {
    if (size_t(start + len) * sizeof(T) > arr(a)->bytes.size()) { pending = true; return; }
    std::memcpy(buf, arr(a)->bytes.data() + size_t(start) * sizeof(T), size_t(len) * sizeof(T));
}
template<class T> void setRegion(jobject a, jsize start, jsize len, const T* buf) {
    if (size_t(start + len) * sizeof(T) > arr(a)->bytes.size()) { pending = true; return; }
    std::memcpy(arr(a)->bytes.data() + size_t(start) * sizeof(T), buf, size_t(len) * sizeof(T));
}
void GetDoubleArrayRegion(JNIEnv*, jdoubleArray a, jsize s, jsize l, jdouble* b) { getRegion(a, s, l, b); }
void GetFloatArrayRegion(JNIEnv*, jfloatArray a, jsize s, jsize l, jfloat* b) { getRegion(a, s, l, b); }
void SetDoubleArrayRegion(JNIEnv*, jdoubleArray a, jsize s, jsize l, const jdouble* b) { setRegion(a, s, l, b); }
void SetLongArrayRegion(JNIEnv*, jlongArray a, jsize s, jsize l, const jlong* b) { setRegion(a, s, l, b); }
// ART may hand out a copy: model that, so a missing release would lose output.
jbyte* GetByteArrayElements(JNIEnv*, jbyteArray a, jboolean*) {
    auto* copy = new jbyte[arr(a)->bytes.size()]; std::memcpy(copy, arr(a)->bytes.data(), arr(a)->bytes.size()); return copy;
}
void ReleaseByteArrayElements(JNIEnv*, jbyteArray, jbyte* p, jint) { delete[] p; }
jshort* GetShortArrayElements(JNIEnv*, jshortArray a, jboolean*) {
    auto* copy = new jshort[arr(a)->bytes.size() / 2]; std::memcpy(copy, arr(a)->bytes.data(), arr(a)->bytes.size()); return copy;
}
void ReleaseShortArrayElements(JNIEnv*, jshortArray a, jshort* p, jint mode) {
    if (mode != JNI_ABORT) std::memcpy(arr(a)->bytes.data(), p, arr(a)->bytes.size());
    delete[] p;
}
void* GetDirectBufferAddress(JNIEnv*, jobject b) { return reinterpret_cast<Direct*>(b)->address; }
jlong GetDirectBufferCapacity(JNIEnv*, jobject b) { return reinterpret_cast<Direct*>(b)->capacity; }
jboolean ExceptionCheck(JNIEnv*) { return pending ? JNI_TRUE : JNI_FALSE; }
jclass FindClass(JNIEnv*, const char* n) { pendingText = n; return reinterpret_cast<jclass>(1); }
jint ThrowNew(JNIEnv*, jclass, const char* m) { pending = true; pendingText += std::string(": ") + m; return 0; }
void DeleteLocalRef(JNIEnv*, jobject) {}

uint64_t state;
uint32_t next() {
    uint64_t z = (state += 0x9E3779B97F4A7C15ull);
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return uint32_t((z ^ (z >> 31)) >> 32);
}
template<class T> Array make(size_t n) { return Array{std::vector<uint8_t>(n * sizeof(T)), sizeof(T)}; }
}

int main(int argc, char** argv) {
    if (argc != 10) { std::fprintf(stderr, "usage\n"); return 1; }
    const std::string mode = argv[1];
    const int w = std::atoi(argv[2]), h = std::atoi(argv[3]), cfa = std::atoi(argv[4]);
    const int offset = std::atoi(argv[5]), stride = std::atoi(argv[6]), shadingOn = std::atoi(argv[7]);
    state = std::strtoull(argv[8], nullptr, 10);

    JNINativeInterface_ t{};
    t.GetArrayLength = GetArrayLength; t.GetDoubleArrayRegion = GetDoubleArrayRegion;
    t.GetFloatArrayRegion = GetFloatArrayRegion; t.SetDoubleArrayRegion = SetDoubleArrayRegion;
    t.SetLongArrayRegion = SetLongArrayRegion; t.GetByteArrayElements = GetByteArrayElements;
    t.ReleaseByteArrayElements = ReleaseByteArrayElements; t.GetShortArrayElements = GetShortArrayElements;
    t.ReleaseShortArrayElements = ReleaseShortArrayElements; t.GetDirectBufferAddress = GetDirectBufferAddress;
    t.GetDirectBufferCapacity = GetDirectBufferCapacity; t.ExceptionCheck = ExceptionCheck;
    t.FindClass = FindClass; t.ThrowNew = ThrowNew; t.DeleteLocalRef = DeleteLocalRef;
    JNIEnv env{}; env.functions = &t;

    // Camera frame: direct memory, arbitrary offset/stride, 10-bit-ish codes with
    // black pedestal, values at and above white, and stride padding garbage.
    const int white = 1023;
    const double black[4] = {64.0, 63.5, 64.25, 65.0};
    std::vector<uint8_t> frame(size_t(offset) + size_t(h - 1) * stride + size_t(w) * 2 + 7);
    for (auto& b : frame) b = uint8_t(next());
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
        int code = 40 + int((int64_t(x) * 700 / w + int64_t(y) * 260 / h + next() % 61) % 1060);
        if (((x / 53) ^ (y / 41)) & 1) code = std::min(code + 200, 1100);
        if (x % 97 == 0) code = white;
        uint8_t* p = frame.data() + offset + size_t(y) * stride + size_t(x) * 2;
        p[0] = uint8_t(code); p[1] = uint8_t(code >> 8);
    }
    Array blackArray = make<jdouble>(4); std::memcpy(blackArray.bytes.data(), black, sizeof black);
    const int cols = shadingOn ? 17 : 0, rows = shadingOn ? 13 : 0;
    Array shading = make<jfloat>(size_t(cols) * rows * 4);
    double maxGain = 1.0;
    for (int i = 0; i < cols * rows * 4; ++i) {
        const int c = (i / 4) % cols, r = (i / 4) / cols;
        const double dx = c / double(cols - 1) - .5, dy = r / double(rows - 1) - .5;
        const float g = float(1.0 + 2.6 * (dx * dx + dy * dy) + (i % 4) * 0.03);
        std::memcpy(shading.bytes.data() + size_t(i) * 4, &g, 4);
        maxGain = std::max(maxGain, double(g));
    }
    const double scale = 1.0 / maxGain;
    Array normalized = make<jshort>(size_t(w) * h), green = make<jdouble>(352);
    Array at = make<jlong>(4), above = make<jlong>(4), near = make<jlong>(4);
    auto o = [](Array& a) { return reinterpret_cast<jobject>(&a); };
    const jfloatArray shadingRef = shadingOn ? reinterpret_cast<jfloatArray>(&shading) : nullptr;

    double ms = 0;
    const auto start = std::chrono::steady_clock::now();
    auto stop = [&] { ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count(); };
    if (mode == "copy") {
        // 3.80: the Java fallback packs rows into new byte[w*h*2], then prepares from it.
        Array bytes = make<jbyte>(size_t(w) * h * 2);
        for (int y = 0; y < h; ++y)
            std::memcpy(bytes.bytes.data() + size_t(y) * w * 2, frame.data() + offset + size_t(y) * stride, size_t(w) * 2);
        Java_com_particlesdevs_photoncamera_m10r_M10RExposureRaw1E_00024Native_prepare(&env, nullptr,
                reinterpret_cast<jbyteArray>(&bytes), 0, w * 2, w, h, cfa, reinterpret_cast<jdoubleArray>(&blackArray), white,
                shadingRef, cols, rows, scale, 4, reinterpret_cast<jshortArray>(&normalized),
                reinterpret_cast<jdoubleArray>(&green), reinterpret_cast<jlongArray>(&at),
                reinterpret_cast<jlongArray>(&above), reinterpret_cast<jlongArray>(&near));
        stop();
    } else {
#ifdef LARGERAW381_DIRECT
        Direct direct{frame.data(), jlong(frame.size())};
        Java_com_particlesdevs_photoncamera_m10r_M10RExposureRaw1E_00024Native_prepareDirect(&env, nullptr,
                reinterpret_cast<jobject>(&direct), offset, stride, w, h, cfa, reinterpret_cast<jdoubleArray>(&blackArray), white,
                shadingRef, cols, rows, scale, 4, reinterpret_cast<jshortArray>(&normalized),
                reinterpret_cast<jdoubleArray>(&green), reinterpret_cast<jlongArray>(&at),
                reinterpret_cast<jlongArray>(&above), reinterpret_cast<jlongArray>(&near));
        stop();
        if (pending) { std::fprintf(stderr, "FAIL %s\n", pendingText.c_str()); return 2; }
        // A buffer one byte short of the last row must be refused, not read.
        Direct shortBuffer{frame.data(), jlong(offset) + jlong(h - 1) * stride + jlong(w) * 2 - 1};
        Array scratch = make<jshort>(size_t(w) * h);
        const bool before = pending;
        Java_com_particlesdevs_photoncamera_m10r_M10RExposureRaw1E_00024Native_prepareDirect(&env, nullptr,
                reinterpret_cast<jobject>(&shortBuffer), offset, stride, w, h, cfa, reinterpret_cast<jdoubleArray>(&blackArray), white,
                shadingRef, cols, rows, scale, 4, reinterpret_cast<jshortArray>(&scratch),
                reinterpret_cast<jdoubleArray>(&green), reinterpret_cast<jlongArray>(&at),
                reinterpret_cast<jlongArray>(&above), reinterpret_cast<jlongArray>(&near));
        if (!pending || before) { std::fprintf(stderr, "FAIL short direct buffer accepted\n"); return 3; }
        pending = false;
#else
        std::fprintf(stderr, "direct mode needs the 3.81 source\n"); return 1;
#endif
    }
    if (pending) { std::fprintf(stderr, "FAIL %s\n", pendingText.c_str()); return 2; }
    std::ofstream out(argv[9], std::ios::binary);
    for (Array* a : {&normalized, &green, &at, &above, &near})
        out.write(reinterpret_cast<const char*>(a->bytes.data()), std::streamsize(a->bytes.size()));
    std::printf("{\"ms\":%.3f}\n", ms);
    return 0;
}
