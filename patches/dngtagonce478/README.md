# 4.78 — DNG writer stores each tag once (DNGTAGONCE478)

On top of the verified 4.77 source (`4.77-m9-colour-cores`).

## The fault

When a 50 MP photo's ISO is pushed, the camera delivers ISO 800 while ISO 1000 was asked for
(3.90, `isoPush390`). The DNG for that photo got two ISO tags (TIFF 34855) in IFD0:

1. `DngCreator.setParameters…` writes the sensor ISO (800).
2. ISOTAG391 (3.91) then calls `setIso(recordedIso)` to record the ISO the JPEG matches (1000).

`tiny_dng_writer`'s `WriteTIFFTag` appended an entry on every call. The IFD was then ordered with
`std::sort`, which gives no fixed order between two equal tags. `M9DngProfileWriter.readDirectory`
refuses an IFD that holds a tag twice ("Duplicate TIFF tag"). So for every pushed photo, the DNG
was kept as the plain RAW without the Leica look, and the app showed "Photo save issue".

- **Who was affected:** M9, Monochrom and M10-R all save their DNG through the same writer and
  profile step.
- **Where it showed up:** 3 of 5 4.77 photos at 50 MP, ISO 1000 asked and 800 delivered.
- **Who was not:** photos without a push were never affected.
- **Since when:** the fault dates from 3.91. Earlier 50 MP test photos were all at ISO 800, so it
  did not show.

## The change

`app/src/main/cpp/deps/tiny_dng_writer.h`, `WriteTIFFTag`: before adding an entry, any entry with
the same tag is removed. Whichever value a caller sets last is the one stored, which is what
ISOTAG391 intended.

- **Out-of-line values:** an entry whose value is longer than 4 bytes leaves its earlier bytes
  unreferenced in the data area. The ISO value fits in its 4-byte entry, so it leaves nothing.
- **Other files:** a DNG with no repeated tag is unchanged, byte for byte.

This header is ignored by `app/src/main/cpp/deps/.gitignore` in the app tree. Its diff is carried
in `source.patch` like any other file, and is pinned in `source-hashes.json`.
`app/src/main/cpp/CMakeLists.txt` pins the header by SHA-256 (M9UPSTREAM2R); the pin moves to
the 4.78 header.
The native delta gate (`patches/jpegperf346/native_delta.py`) now takes a comma-separated list of
changed libraries; from 4.78 it expects `libdngCreator.so`'s code to differ from 3.64 as well as
`libm9color.so`'s. Every other library must still match 3.64.

Markers:
- `m9_dng_tag_once478` is exported from `libdngCreator.so`, which carries the string
  `DNGTAGONCE478_later_write_replaces`. `patches/exactperf1a/package.py` checks both ABIs.
- `isoPush390.dngTagOnce478` in the sidecar names the writer.

## Verification (`host/build.sh SOURCE_TREE WORK_DIR`)

The script builds the app's own `dngCreator.cpp` twice on the host:
- with the 4.78 writer;
- with the 4.77 writer, recovered by reversing this stage's header change from `source.patch`.

Each build drives the `DngCreator` methods in the order `ImageSaver.saveSingleRaw` calls them,
writes small synthetic DNGs, and reads IFD0 back with `M9DngProfileWriter.readDirectory`'s rules.

| File | Writes |
|---|---|
| `plain` | sensor ISO 800, no push |
| `push` | ISO 800 from `setParameters`, then ISO 1000 from ISOTAG391 |
| `pushref` | ISO 1000 once, everything else as `push` |

Checks:
- **4.78, every file:** the profile writer's rules accept IFD0, and there is exactly one ISO tag
  with the expected value.
- **4.78:** `push` is byte-identical to `pushref`, and a repeated write gives the same bytes.
- **4.77 vs 4.78:** `plain` and `pushref` are byte-identical.
- **4.77 `push`:** reproduces the fault ("Duplicate TIFF tag", ISO tags `[1000,800]`).

Local result: 13/13 pass. Two deliberate breaks were caught:
- keeping the first ISO instead of the last: 2 failures;
- the unfixed writer: 3 failures.

## Not checked here

- **On the phone:** a pushed 50 MP photo should now save its DNG with the Leica look and no
  "Photo save issue".
- **Lightroom:** that it shows ISO 1000 for such a DNG.
- **Earlier DNGs:** files already saved without the look are left as they are.
