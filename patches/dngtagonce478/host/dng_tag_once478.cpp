// DNGTAGONCE478 host check. Drives the app's own native DNG creator (dngCreator.cpp and the
// tiny_dng_writer.h it includes) in the order ImageSaver.saveSingleRaw calls it, writes small
// synthetic DNGs, and reads IFD0 back with the same rules M9DngProfileWriter.readDirectory
// applies before it embeds the Leica look (classic little-endian TIFF, each tag once, one IFD).
//
//   dng_tag_once478 write DIR          writes plain, push, pushref and plain_again DNGs
//   dng_tag_once478 check NEW [OLD]    checks NEW; with OLD (the 4.77 writer) also compares
//
// plain        sensor ISO 800 written once (a photo without the 50 MP ISO push)
// push         ISO 800 from setParameters, then the push's recorded ISO 1000 (ISOTAG391)
// pushref      ISO 1000 written once, everything else as push
// plain_again  plain written a second time, to show the output is deterministic
#include "dngCreator.cpp"

#include <cmath>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <map>
#include <string>
#include <vector>

namespace {

const int kWidth = 64;
const int kHeight = 48;

std::vector<unsigned char> readFile(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    return std::vector<unsigned char>((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
}

// push: the 50 MP ISO push's baseline exposure. recordedIso != 0: the push's second ISO write.
bool writeDng(const std::string& path, unsigned short sensorIso, bool push, unsigned short recordedIso) {
    DngCreator c;
    // DngCreator.setParameters(parameters, captureDateTime, physicalSingleRaw=true, noise).
    c.setDescription("DNGTAGONCE478 synthetic host frame");
    c.setSoftware("M9Cam v4.78 host check");
    c.setDateTime("2026:12:21 07:00:00");
    const double noise[6] = {2.0e-5, 1.0e-7, 2.0e-5, 1.0e-7, 2.0e-5, 1.0e-7};
    c.setNoiseProfile(noise, 6);
    c.setMake("Synthetic");
    c.setModel("Host");
    c.setUniqueCameraModel("Host-Synthetic-Synthetic");
    c.setIso(sensorIso);
    c.setExposureTime(1.0 / 60.0);
    c.setFocalLength(6.0);
    c.setAperture(1.6);
    const unsigned short black[4] = {64, 64, 64, 64};
    c.setBlackLevel(black);
    c.setWhiteLevel(1023.0);
    const double cm1[9] = {0.9, -0.3, -0.1, -0.4, 1.2, 0.2, -0.1, 0.2, 0.6};
    const double cm2[9] = {1.1, -0.4, -0.2, -0.3, 1.3, 0.1, -0.05, 0.15, 0.7};
    const double fm1[9] = {0.6, 0.3, 0.1, 0.2, 0.8, 0.0, 0.0, 0.1, 0.7};
    const double cal[9] = {1, 0, 0, 0, 1, 0, 0, 0, 1};
    c.setColorMatrix1(cm1);
    c.setColorMatrix2(cm2);
    c.setForwardMatrix1(fm1);
    c.setForwardMatrix2(fm1);
    c.setCameraCalibration1(cal);
    c.setCameraCalibration2(cal);
    c.setCalibrationIlluminant1(17);
    c.setCalibrationIlluminant2(21);
    const double neutral[3] = {0.52, 1.0, 0.61};
    c.setAsShotNeutral(neutral);
    c.setCFAPattern(0);
    c.setOrientation(0);
    // ImageSaver.saveSingleRaw: the M9 baseline exposure plus the push, then ISOTAG391.
    const double pushEv = push ? std::log2(1.25) : 0.0;
    c.setBaselineExposure(-0.5 + pushEv);
    if (recordedIso != 0) c.setIso(recordedIso);
    c.setCompression(false);

    std::vector<unsigned short> raw(static_cast<size_t>(kWidth) * kHeight);
    for (int y = 0; y < kHeight; ++y)
        for (int x = 0; x < kWidth; ++x)
            raw[static_cast<size_t>(y) * kWidth + x] = static_cast<unsigned short>(64 + ((x * 13 + y * 29) % 900));
    size_t size = 0;
    void* dng = c.createDng(raw.data(), kWidth, kHeight, size);
    if (!dng || size == 0) return false;
    std::ofstream out(path, std::ios::binary);
    out.write(static_cast<const char*>(dng), static_cast<std::streamsize>(size));
    free(dng);  // as DngCreator_freeDNG
    return static_cast<bool>(out);
}

struct Entry { unsigned tag, type, count, value; };

unsigned u16(const std::vector<unsigned char>& b, size_t o) { return b[o] | (b[o + 1] << 8); }
unsigned u32(const std::vector<unsigned char>& b, size_t o) {
    return b[o] | (b[o + 1] << 8) | (b[o + 2] << 16) | (static_cast<unsigned>(b[o + 3]) << 24);
}

// The rules of M9DngProfileWriter.readRoot/readDirectory. Returns "" when they accept the file.
std::string readRoot(const std::vector<unsigned char>& b, std::vector<Entry>* entries) {
    if (b.size() < 8 || b[0] != 'I' || b[1] != 'I' || b[2] != 42 || b[3] != 0) return "Classic little-endian TIFF required";
    const size_t pos = u32(b, 4);
    if (pos < 8 || pos > b.size() - 6) return "Invalid IFD offset";
    const unsigned count = u16(b, pos);
    if (count == 0 || count > 4096 || pos + 6 + 12ull * count > b.size()) return "Invalid IFD size";
    std::map<unsigned, int> seen;
    std::string err;
    for (unsigned i = 0; i < count; ++i) {
        const size_t o = pos + 2 + 12ull * i;
        Entry e{u16(b, o), u16(b, o + 2), u32(b, o + 4), u32(b, o + 8)};
        entries->push_back(e);
        if (seen[e.tag]++ && err.empty()) err = "Duplicate TIFF tag";
    }
    if (!err.empty()) return err;
    if (u32(b, pos + 2 + 12ull * count) != 0) return "Unexpected chained IFD";
    return "";
}

std::vector<unsigned> isoValues(const std::vector<Entry>& entries) {
    std::vector<unsigned> v;
    for (const Entry& e : entries)
        if (e.tag == 34855) v.push_back(e.type == 3 && e.count == 1 ? (e.value & 0xffff) : 0xffffffffu);
    return v;
}

int failures = 0;
void expect(bool ok, const std::string& what) {
    std::printf("%s  %s\n", ok ? "PASS" : "FAIL", what.c_str());
    if (!ok) ++failures;
}

std::string list(const std::vector<unsigned>& v) {
    std::string s = "[";
    for (size_t i = 0; i < v.size(); ++i) s += (i ? "," : "") + std::to_string(v[i]);
    return s + "]";
}

}  // namespace

int main(int argc, char** argv) {
    if (argc == 3 && std::string(argv[1]) == "write") {
        const std::string d = argv[2];
        const bool ok = writeDng(d + "/plain.dng", 800, false, 0) && writeDng(d + "/push.dng", 800, true, 1000) &&
                        writeDng(d + "/pushref.dng", 1000, true, 0) && writeDng(d + "/plain_again.dng", 800, false, 0);
        std::printf("%s\n", ok ? "written" : "write failed");
        return ok ? 0 : 1;
    }
    if ((argc == 3 || argc == 4) && std::string(argv[1]) == "check") {
        const std::string n = argv[2];
        for (const char* name : {"plain", "push", "pushref", "plain_again"}) {
            std::vector<Entry> entries;
            const std::string why = readRoot(readFile(n + "/" + name + ".dng"), &entries);
            expect(why.empty(), std::string("4.78 ") + name + ".dng: profile writer reads IFD0" + (why.empty() ? "" : " (" + why + ")"));
            const std::vector<unsigned> iso = isoValues(entries);
            const unsigned want = std::string(name).rfind("push", 0) == 0 ? 1000 : 800;
            expect(iso == std::vector<unsigned>{want}, std::string("4.78 ") + name + ".dng: one ISO tag, " +
                   std::to_string(want) + " (found " + list(iso) + ")");
        }
        expect(readFile(n + "/push.dng") == readFile(n + "/pushref.dng"),
               "4.78 push.dng (ISO 800 then 1000) is byte-identical to pushref.dng (ISO 1000 once)");
        expect(readFile(n + "/plain.dng") == readFile(n + "/plain_again.dng"), "4.78 writer output is deterministic");
        if (argc == 4) {
            const std::string o = argv[3];
            expect(readFile(o + "/plain.dng") == readFile(n + "/plain.dng"),
                   "plain.dng (no push) is byte-identical to the 4.77 writer's");
            expect(readFile(o + "/pushref.dng") == readFile(n + "/pushref.dng"),
                   "pushref.dng (ISO written once) is byte-identical to the 4.77 writer's");
            std::vector<Entry> entries;
            const std::string why = readRoot(readFile(o + "/push.dng"), &entries);
            expect(why == "Duplicate TIFF tag" && isoValues(entries).size() == 2,
                   "4.77 push.dng reproduces the fault: " + (why.empty() ? std::string("accepted") : why) +
                   ", ISO tags " + list(isoValues(entries)));
        }
        std::printf("%s\n", failures ? "DNGTAGONCE478 FAILED" : "DNGTAGONCE478 OK");
        return failures ? 1 : 0;
    }
    std::fprintf(stderr, "usage: %s write DIR | check NEWDIR [OLDDIR]\n", argv[0]);
    return 2;
}
