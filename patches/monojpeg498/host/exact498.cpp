// JPEGGREY498: the grey strip encoder against a plain one written from the JPEG standard and from the
// description of the "slow integer" transform, one block and one bit at a time.
//   exact498 ROUNDS SEED
// Every round is a picture of random size and content, random tables and random Huffman codes, cut into
// strips. The compressed bytes, the measurement, and the refusal of coloured or clear pixels must agree.
#include "jpegstrip498.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>

namespace {
std::mt19937_64 rng;
int pick(int from, int to) { return from + static_cast<int>(rng() % static_cast<uint64_t>(to - from + 1)); }

struct Plain {   // the plain encoder
    int quant[64];                             // file order
    uint32_t code[4][256]; int length[4][256]; // 0, 1: DC of brightness, colour; 2, 3: AC
    std::vector<int> bits;

    void put(uint32_t v, int n) { for (int i = n - 1; i >= 0; --i) bits.push_back(v >> i & 1); }
    void symbol(int table, int s) { if (!length[table][s]) { std::puts("no code"); std::exit(2); } put(code[table][s], length[table][s]); }

    static int64_t down(int64_t v, int n) { return (v + (int64_t(1) << (n - 1))) >> n; }
    /** Eight values, `step` apart. first: results are kept four times too large; else that is removed. */
    static void line(int64_t* d, int step, bool first) {
        int64_t v[8]; for (int i = 0; i < 8; ++i) v[i] = d[i * step];
        const double c[] = {0.298631336, 0.390180644, 0.541196100, 0.765366865, 0.899976223, 1.175875602, 1.501321110,
                            1.847759065, 1.961570560, 2.053119869, 2.562915447, 3.072711026};
        int64_t f[12]; for (int i = 0; i < 12; ++i) f[i] = static_cast<int64_t>(c[i] * 8192 + 0.5);
        const int64_t s0 = v[0] + v[7], s1 = v[1] + v[6], s2 = v[2] + v[5], s3 = v[3] + v[4];
        const int64_t o0 = v[3] - v[4], o1 = v[2] - v[5], o2 = v[1] - v[6], o3 = v[0] - v[7];   // tmp4..7
        const int n = first ? 11 : 15;
        const int64_t a = s0 + s3, b = s1 + s2, e = s0 - s3, g = s1 - s2;
        d[0] = first ? (a + b) * 4 : down(a + b, 2);
        d[4 * step] = first ? (a - b) * 4 : down(a - b, 2);
        d[2 * step] = down((g + e) * f[2] + e * f[3], n);
        d[6 * step] = down((g + e) * f[2] - g * f[7], n);
        const int64_t z5 = (o0 + o2 + o1 + o3) * f[5];
        const int64_t z1 = -(o0 + o3) * f[4], z2 = -(o1 + o2) * f[10], z3 = -(o0 + o2) * f[8] + z5, z4 = -(o1 + o3) * f[1] + z5;
        d[7 * step] = down(o0 * f[0] + z1 + z3, n);
        d[5 * step] = down(o1 * f[9] + z2 + z4, n);
        d[3 * step] = down(o2 * f[11] + z2 + z3, n);
        d[1 * step] = down(o3 * f[6] + z1 + z4, n);
    }
    static int size(int v) { int n = 0; for (v = std::abs(v); v; v >>= 1) ++n; return n; }
    void number(int v, int n) { put(static_cast<uint32_t>(v < 0 ? v + (1 << n) - 1 : v), n); }

    int block(const std::vector<uint8_t>& g, int width, int rows, int x0, int y0, int last) {
        int64_t d[64];
        for (int y = 0; y < 8; ++y) for (int x = 0; x < 8; ++x)
            d[y * 8 + x] = g[static_cast<size_t>(std::min(y0 + y, rows - 1)) * static_cast<size_t>(width) + static_cast<size_t>(std::min(x0 + x, width - 1))] - 128;
        for (int y = 0; y < 8; ++y) line(d + 8 * y, 1, true);
        for (int x = 0; x < 8; ++x) line(d + x, 8, false);
        int q[64], at = 0;
        for (int s = 0; s < 15; ++s) for (int i = 0; i <= s; ++i) {   // the zigzag, walked
            const int y = s & 1 ? i : s - i, x = s - y;
            if (y > 7 || x > 7) continue;
            const int64_t v = d[y * 8 + x], by = quant[at] * 8, m = (std::llabs(v) + by / 2) / by;
            q[at++] = static_cast<int>(v < 0 ? -m : m);
        }
        const int n = size(q[0] - last);
        symbol(0, n); number(q[0] - last, n);
        int run = 0;
        for (int k = 1; k < 64; ++k) {
            if (!q[k]) { ++run; continue; }
            for (; run > 15; run -= 16) symbol(2, 0xf0);
            symbol(2, run << 4 | size(q[k])); number(q[k], size(q[k])); run = 0;
        }
        if (run) symbol(2, 0);
        return q[0];
    }

    std::vector<uint8_t> encode(const std::vector<uint8_t>& g, int width, int rows) {
        bits.clear();
        int last = 0;
        for (int y = 0; y < rows; y += 16) for (int x = 0; x < width; x += 16) {
            for (int k = 0; k < 4; ++k) {
                const int bx = x + (k & 1) * 8, by = y + (k >> 1) * 8;
                if (bx < width && by < rows) last = block(g, width, rows, bx, by, last);
                else { symbol(0, 0); symbol(2, 0); }   // a filler: as the block before, and flat
            }
            for (int k = 0; k < 2; ++k) { symbol(1, 0); symbol(3, 0); }
        }
        while (bits.size() % 8) bits.push_back(1);
        std::vector<uint8_t> out;
        for (size_t i = 0; i < bits.size(); i += 8) {
            int v = 0; for (size_t j = 0; j < 8; ++j) v = v << 1 | bits[i + j];
            out.push_back(static_cast<uint8_t>(v));
            if (v == 255) out.push_back(0);
        }
        return out;
    }
};

/** A Huffman segment with every symbol of `symbols`, in random order and with random code lengths. */
void segment(std::vector<uint8_t>& file, int id, std::vector<int> symbols, Plain& plain, int table) {
    std::shuffle(symbols.begin(), symbols.end(), rng);
    std::vector<int> lengths;
    // Split codes until there are enough: a complete tree; then one code of all ones must stay unused.
    std::vector<int> tree{1, 1};
    while (tree.size() < symbols.size() + 1) {
        std::vector<size_t> can;
        for (size_t i = 0; i < tree.size(); ++i) if (tree[i] < 16) can.push_back(i);
        // Mostly the shortest, or the tree could not hold all symbols in 16 bits.
        size_t at = can[0];
        for (size_t i : can) if (tree[i] < tree[at]) at = i;
        if (pick(0, 5) == 0 && tree.size() > 20) at = can[static_cast<size_t>(pick(0, static_cast<int>(can.size()) - 1))];
        ++tree[at]; tree.push_back(tree[at]);
    }
    std::sort(tree.begin(), tree.end());
    tree.pop_back();
    uint8_t counts[16] = {};
    for (int n : tree) ++counts[n - 1];
    const size_t size = 19 + symbols.size();
    file.insert(file.end(), {0xff, 0xc4, static_cast<uint8_t>(size >> 8), static_cast<uint8_t>(size), static_cast<uint8_t>(id)});
    file.insert(file.end(), counts, counts + 16);
    uint32_t code = 0; size_t s = 0;
    for (int n = 1; n <= 16; ++n, code <<= 1) for (int i = 0; i < counts[n - 1]; ++i) {
        plain.code[table][symbols[s]] = code++; plain.length[table][symbols[s]] = n;
        file.push_back(static_cast<uint8_t>(symbols[s++]));
    }
}

std::vector<uint8_t> picture(int width, int height) {
    std::vector<uint8_t> g(static_cast<size_t>(width) * static_cast<size_t>(height));
    const int kind = pick(0, 7), noise = pick(0, 1) ? pick(1, 200) : pick(0, 6), flat = pick(0, 255);
    const double fx = pick(1, 900) / 1000.0, fy = pick(1, 900) / 1000.0;
    for (int y = 0; y < height; ++y) for (int x = 0; x < width; ++x) {
        int v;
        switch (kind) {
            case 0: v = flat; break;
            case 1: v = x * 255 / width; break;
            case 2: v = static_cast<int>(rng() & 255); break;
            case 3: v = (x / 3 + y / 5) & 1 ? 255 : 0; break;
            case 4: v = static_cast<int>(127.5 + 127.5 * std::sin(x * fx) * std::cos(y * fy)); break;
            case 5: v = (rng() & 1) ? 255 : 0; break;
            case 6: v = (x ^ y) & 1 ? 255 : 0; break;
            default: v = y * 255 / height; break;
        }
        if (kind != 0 || (flat & 1)) v += pick(-noise, noise) / 2;
        g[static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x)] = static_cast<uint8_t>(std::min(255, std::max(0, v)));
    }
    return g;
}

/** Which of `cells` a sample belongs to: the last whose first sample, c * size / cells, is not past it. */
int cell(int at, int size, int cells) { int c = cells - 1; while (static_cast<int64_t>(c) * size / cells > at) --c; return c; }

void must(bool ok, const char* what, long round) { if (!ok) { std::printf("round %ld: %s\n", round, what); std::exit(1); } }
}  // namespace

int main(int argc, char** argv) {
    const long rounds = argc > 1 ? std::atol(argv[1]) : 300;
    rng.seed(argc > 2 ? std::strtoull(argv[2], nullptr, 10) : 1);
    // Every quantisation step, and every value the transform can give.
    for (int q = 1; q < 256; ++q) {
        uint8_t all[64]; std::fill(all, all + 64, static_cast<uint8_t>(q));
        jpegstrip498::Tables t;
        must(t.quantisation(all), "step refused", q);
        const uint32_t half = t.half[9], reciprocal = t.reciprocal[9], scale = t.scale[9], by = static_cast<uint32_t>(q) * 8;
        for (uint32_t v = 0; v <= 32768; ++v)
            must(((((v + half) & 0xffff) * reciprocal >> 16) * scale >> 16) == (v + by / 2) / by, "different division", q);
    }
    long strips = 0, bytes = 0, refused = 0;
    jpegstrip498::Strip* kept = nullptr;
    for (long round = 0; round < rounds; ++round) {
        const int width = pick(0, 3) ? pick(1, 260) : pick(1, 24), height = pick(0, 3) ? pick(1, 200) : pick(1, 20);
        const std::vector<uint8_t> g = picture(width, height);
        const size_t stride = static_cast<size_t>(width) * 4 + static_cast<size_t>(pick(0, 3)) * 4;
        std::vector<uint8_t> rgba(stride * static_cast<size_t>(height), 77);
        for (int y = 0; y < height; ++y) for (int x = 0; x < width; ++x) {
            uint8_t* p = &rgba[static_cast<size_t>(y) * stride + static_cast<size_t>(x) * 4];
            p[0] = p[1] = p[2] = g[static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x)]; p[3] = 255;
        }
        Plain plain{};
        uint8_t quant[64];
        const int coarse = pick(0, 3) == 0 ? 255 : pick(1, 24);
        for (int k = 0; k < 64; ++k) plain.quant[k] = quant[k] = static_cast<uint8_t>(pick(0, 9) ? pick(1, coarse) : 1);
        std::vector<int> dc, ac;
        for (int n = 0; n <= 11; ++n) dc.push_back(n);
        ac = {0, 0xf0};
        for (int run = 0; run < 16; ++run) for (int n = 1; n <= 10; ++n) ac.push_back(run << 4 | n);
        std::vector<uint8_t> codes;
        segment(codes, 0x00, dc, plain, 0); segment(codes, 0x10, ac, plain, 2);
        segment(codes, 0x01, dc, plain, 1); segment(codes, 0x11, ac, plain, 3);

        jpegstrip498::Tables tables;
        must(tables.quantisation(quant), "quantisation table refused", round);
        must(tables.huffman(codes.data(), codes.size()), "Huffman codes refused", round);
        must(!jpegstrip498::Tables().huffman(codes.data(), codes.size() - static_cast<size_t>(pick(1, 200))), "cut Huffman codes taken", round);
        jpegstrip498::Strip strip(tables);
        kept = &strip;
        jpegstrip498::Tally tally;
        const int rows = pick(0, 1) ? 64 : 16 * pick(1, 6);
        std::vector<int> order;
        for (int top = 0; top < height; top += rows) order.push_back(top);
        std::shuffle(order.begin(), order.end(), rng);
        for (int top : order) {
            const int n = std::min(rows, height - top);
            must(kept->encode(rgba.data(), stride, width, height, top, n, &tally), "grey rows refused", round);
            const std::vector<uint8_t> want = plain.encode(std::vector<uint8_t>(g.begin() + static_cast<long>(top) * width,
                    g.begin() + static_cast<long>(top + n) * width), width, n);
            must(strip.size == want.size() && std::equal(want.begin(), want.end(), strip.out.begin()), "different bytes", round);
            must(strip.out.size() >= strip.size + 2, "no room for a marker", round);
            ++strips; bytes += static_cast<long>(want.size());
        }
        jpegstrip498::Tally plainly;
        for (int y = 0; y < height; ++y) for (int x = 0; x < width; ++x) {
            const int v = g[static_cast<size_t>(y) * static_cast<size_t>(width) + static_cast<size_t>(x)];
            const int at = cell(y, height, 16) * 22 + cell(x, width, 22);
            plainly.sums[at] += v; ++plainly.counts[at];
            ++plainly.histogram[(cell(y, height, 4) * 6 + cell(x, width, 6)) * 256 + v];
        }
        must(std::memcmp(&tally, &plainly, sizeof tally) == 0, "different measurement", round);

        // One pixel that is not grey, or not opaque.
        const int x = pick(0, width - 1), y = pick(0, height - 1), channel = pick(0, 3);
        uint8_t& one = rgba[static_cast<size_t>(y) * stride + static_cast<size_t>(x * 4 + channel)];
        one = static_cast<uint8_t>(one ^ (1 << pick(0, 7)));
        must(!strip.encode(rgba.data(), stride, width, height, y / 16 * 16, std::min(16, height - y / 16 * 16), nullptr), "coloured or clear pixel taken", round);
        ++refused;
    }
    std::printf("exact498: %ld pictures, %ld strips, %ld bytes identical to the plain encoder; %ld unsuitable strips declined\n", rounds, strips, bytes, refused);
}
