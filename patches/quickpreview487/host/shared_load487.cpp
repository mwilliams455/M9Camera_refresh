// SHAREDLOAD487: the demosaic input that all workers convert together equals, bit for bit, the input
// one thread converted row by row, for every band of frames with full, short and very short last bands.
#include "session.h"

#include <cstdio>
#include <cstring>

using m10r_amaze1a::BandRows;
using m10r_amaze1a::Session;

int main() {
    long windows = 0;
    for (int width : {64, 97, 1024}) for (int height : {64, 256, 257, 271, 300, 512, 527, 1031})
    for (int cfa = 0; cfa < 4; ++cfa) for (int workers : {1, 3, 8}) {
        std::vector<uint16_t> raw(size_t(width) * height);
        uint32_t state = 487u + width * 31u + height;
        for (auto& value : raw) { state ^= state << 13; state ^= state >> 17; state ^= state << 5; value = uint16_t(state); }
        Session one(width, height, cfa, 0.4, 0.66, 0.285, 1), shared(width, height, cfa, 0.4, 0.66, 0.285, workers);
        std::vector<uint16_t> rowScratch, bandScratch;
        for (int top = 0; top < height; top += BandRows) {
            const int rows = std::min(BandRows, height - top);
            one.loadWindowFor(top, rows, [&](int y, uint16_t* out) {
                std::memcpy(out, raw.data() + size_t(y) * width, size_t(width) * 2);
            }, rowScratch);
            shared.loadWindowShared(top, rows, [&](int first, int count, uint16_t* out) {
                std::memcpy(out, raw.data() + size_t(first) * width, size_t(count) * width * 2);
            }, bandScratch);
            const size_t used = size_t(one.loadedRows - one.windowTop) * width * sizeof(float);
            if (one.windowTop != shared.windowTop || one.loadedRows != shared.loadedRows ||
                    std::memcmp(one.input.data(), shared.input.data(), used) != 0) {
                std::fprintf(stderr, "SHAREDLOAD487 differs: %dx%d cfa %d workers %d top %d\n", width, height, cfa, workers, top);
                return 1;
            }
            one.nextRow = shared.nextRow = top + rows; // What process() does after a band.
            ++windows;
        }
    }
    std::printf("SHAREDLOAD487 %ld windows identical\n", windows);
    return 0;
}
