# M9Cam 4.95 · Monochrom RAWs and diagnostic files no longer wait for the whole photo folder

Based on 4.94. Version code 27508. No new switches. Photos, RAWs, the viewfinder and the shutter do not change.

## What the 24 December photos showed

One 50 MP photo per mode with 4.94 on the test phone (Xiaomi 15 Ultra, main camera):

| | Measured |
|---|---|
| Press to exposure, M9 / Monochrom / M10-R | 205 / 195 / 206 ms (M10-R in 4.92: 379 ms) |
| Monochrom RAW, from staged to in the folder | 5,099 ms |
| of which reading the names of all 9,123 files in the RAW folder | 4,407 ms |
| Diagnostic files: reading 6,343 names, once per start and folder | 3,813 ms |
| Monochrom's finished-picture measurement, one core, before the JPEG | 1,080 ms of a 1,805 ms render |

The folder was read to learn one thing: whether one file name is free. It still ran when the next photo was taken.

## One name instead of the whole folder (`SAFPROBE495`)

Android's storage interface can only list a folder. The phone's own storage provider, though, names a document by its
path, so `SafChildProbe495` asks it for that one name.

- **Monochrom RAW** (`MonoDngPublicWriter1B.finalName495`), the check before the final rename: "taken" counts when the
  provider returns that very document. "Free" counts only if the provider also finds, asked in the same way, the
  temporary file it has just created in the same folder. Any other answer, and any other provider, reads the whole
  folder as before. The rename never replaces a file, and the final name and the full content are still verified after
  it. Recovery after a restart keeps the full listing.
- **Diagnostic files** (`DiagnosticSafWriter1B`): a file this process wrote is known; any other name is asked for alone. If
  "free" is wrong, creating the file gives another name; that empty file is removed and the folder is read, as before.

## Monochrom's measurements on several cores (`MONOMEASURE495`)

- The finished-picture measurement uses M9's row-band scan (3.46), with the same integer sums. M9's took 89 to 188 ms on
  the phone for the same number of pixels.
- The RAW placement measurement, which runs beside the JPEG and holds the next photo's turn, uses eight fixed bands.

## New in the photo's JSON

- `shutter494`: `lensPositionAtPress`, `lensPositionInPhoto`, `focusStateInPhoto`, `lensStateInPhoto`. All three photos
  were already in focus at the press and still waited 60 to 90 ms for the camera to confirm it. If the lens never moves
  in that time, a later version can skip the wait.
- `phoneState495` inside it: thermal status and headroom, battery temperature, processor limits and speeds. The M10-R photo's
  steps all took 1.3 to 2.8 times as long as in 4.92, and nothing recorded says whether the phone was warm or busy.
- `linearDngPublishing494.publicConflictCheck495`: `one_name` or `whole_folder`. `publicSafDetails.oneNameAnswers` counts
  the same for diagnostic files.

## Tests

- `PhoneStorage495` stands in for Android's storage provider: the framework's own `DocumentsProvider` over a real folder.
- `SafChildProbe495Test`, `MonoDngPublicWriter495Test`, `DiagnosticSafWriter495Test`: no listing for new, known or earlier
  files; a file that is already there is never replaced, even when the provider wrongly calls the name free; unclear
  answers, a missing witness and other providers read the folder as before.
- `MonoMeasure495Test`: both measurements equal a one-core count, pixel by pixel. `ShutterTiming495Test`: the records.
- Four deliberate faults (no witness, unclear taken as free, a taken name ignored, a lost band) each fail these tests.

## Expected, not measured

- Monochrom RAW in the folder about 0.7 s after it is staged instead of 5.1 s.
- Monochrom JPEG about 0.3 to 0.9 s sooner, depending on how busy the phone is.
