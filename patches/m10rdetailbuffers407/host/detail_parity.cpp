// Compare the 4.06 and current production kernels on the same padded bitmap.
#define m10r_detail4a reference_detail
#include "baseline_detail.h"
#undef m10r_detail4a
#include "m10rDetail4A.h"
#include <array>
#include <iostream>
#include <random>
#include <stdexcept>

using Bitmap = std::vector<uint8_t>;

template<class Options>
Options settings(bool luma, bool chroma, int threads, int gain) {
    Options options;
    options.threads = threads;
    options.edgeGainWord = gain;
    options.bandRows = 31;
    options.lumaGate = luma ? 0.0 : 1e6;
    options.chromaKneeLo = chroma ? 0.0 : 1e6;
    return options;
}

template<class T, size_t N>
bool sameBins(const T (&a)[N], const T (&b)[N]) {
    return std::memcmp(a, b, sizeof(a)) == 0;
}

int main() {
    const int width = 713, height = 137, stride = width * 4 + 13;
    Bitmap input(static_cast<size_t>(height) * stride);
    std::mt19937 random(2274);
    for (uint8_t& value : input) value = static_cast<uint8_t>(112 + random() % 32);
    std::array<uint16_t, 16384> edgeScale;
    for (size_t i = 0; i < edgeScale.size(); ++i) edgeScale[i] = i % 1024;

    for (bool luma : {false, true}) {
        for (bool chroma : {false, true}) {
            for (int gain : {0, -1, 198}) {
                const int threads = gain == 0 ? 1 : 4;
                const int iso = gain == 0 ? 160 : (gain < 0 ? 640 : 1250);
                Bitmap reference = input, actual = input;
                reference_detail::Stats a;
                m10r_detail4a::Stats b;
                const auto oldSettings = settings<reference_detail::Options>(luma, chroma, threads, gain);
                const auto newSettings = settings<m10r_detail4a::Options>(luma, chroma, threads, gain);
                auto oldCount = reference_detail::run(reference.data(), width, height, stride,
                        iso, edgeScale.data(), oldSettings, a);
                auto newCount = m10r_detail4a::run(actual.data(), width, height, stride,
                        iso, edgeScale.data(), newSettings, b);
                if (oldCount < 0 || oldCount != newCount || reference != actual ||
                    a.affected != b.affected || a.coreMin != b.coreMin || a.coreMax != b.coreMax ||
                    a.lumaNrApplied != luma || b.lumaNrApplied != luma ||
                    a.chromaNrApplied != chroma || b.chromaNrApplied != chroma ||
                    !sameBins(a.sigmaY, b.sigmaY) || !sameBins(a.sigmaCb, b.sigmaCb) ||
                    !sameBins(a.sigmaCr, b.sigmaCr) || !sameBins(a.sigmaHp, b.sigmaHp) ||
                    !sameBins(a.samplesY, b.samplesY) || !sameBins(a.samplesHp, b.samplesHp)) {
                    throw std::runtime_error("Detail pixels, padding, filter selection or statistics changed");
                }
                if (luma && !chroma && b.scratchBytes >= a.scratchBytes)
                    throw std::runtime_error("Luma-only filter retained unused chroma buffers");
            }
        }
    }
    std::cout << "PASS: 12 M10-R detail cases match 4.06\n";
}
