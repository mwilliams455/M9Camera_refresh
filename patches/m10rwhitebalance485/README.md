# M9Cam 4.85 · The white fix is the M10-R's Auto white, and M10-R photos use up to 8 cores

Based on 4.84. Version code 27498. Two changes, both M10-R only:

1. The white balance fix that 4.81 to 4.84 saved as a second JPEG (`_B_WhiteFix`) is now the photo itself.
   Its switch and the second JPEG are gone.
2. The M10-R render uses up to 8 processor cores instead of 4. The pixels are the same.

The two M10-R test switches from 4.83 (backlit subject exposure) and 4.84 (live meter at 50 MP) are
unchanged and still off by default. M9 and Monochrom photos are unchanged.

## The white fix, now permanent

The fix is 4.82's, chosen by the user over the photo's old white on their own pictures:

- **One red number per calibration light.** 1.30 on the phone's lamp calibration, 1.55 on its daylight one,
  and the phone's own DNG interpolation fades between them. One number, 1.4547, for every light left whites
  magenta under household lamps and slightly green in daylight.
- **The middle of the Leica selector's answers** to 25 slightly nudged translations, so a tiny change of
  framing no longer flips the white in mixed light.

Why these numbers, what they were measured on and how firm they are: `patches/m10rwhitefix481/README.md`
and `patches/m10rwhitedaylight482/README.md`. **1.55 remains a judgement within a measured range**, not a
measured value.

### Where it now applies

| | 4.84 | 4.85 |
|---|---|---|
| `IMG_….jpg`, M10-R Auto | old white | fixed white |
| `IMG_…_B_WhiteFix.jpg` | with the switch on | not saved |
| DNG | old white, one red number | fixed white, both red numbers |
| Live view | old white | the same fix, 9 answers |
| Phone-white fallback, photo and live view | one red number | both red numbers |

**The DNG** carries the fixed white as its as-shot neutral, and each of its two calibration matrices carries
its own red number, so a RAW editor that opens it at another temperature uses the right one.

**The live view** asks 9 of the photo's 25 questions (the outer and middle nudges) at each white balance
reading, about four times a second, on its own thread. Only the first, un-nudged answer moves the
daylight tracker (`M10RDaylight454`); the others follow its decision. With fewer than 5 answers it shows
the single one.

**Which lenses.** Only a lens with a registered translation and both red numbers: the test phone's main
camera, whatever its name or build properties say. Every other lens keeps its own translation and the
selector's single answer, exactly as before. Manual white balance is untouched.

## Up to 8 cores

| Step | Before | Now |
|---|---|---|
| Demosaic (AMaZE) | 4 | 8 |
| Colour and tone | 4 equal shares | 8, each taking the next block of 16,384 pixels |
| Noise and edge detail | 4 | 8 |
| Noise filter bands | 4 | as many as fit in the memory 4 of them already used at 50 MP |

Phones mix fast and slow cores, so equal shares would wait for the slowest one. The noise filter needs its
own planes per worker, 42 MB each at 50 MP, so there it stays at 4; at 12.5 MP all 8 fit, 195 MB in total
instead of 116. At 50 MP the total is 303 MB, as before. M9 photos already used up to 8 cores.

## Sidecar

`m10rPhotoWhiteBalance.whiteFix481`, revision `M10R_WHITE485`:

- `status`: `APPLIED`, `TOO_FEW_PICKS`, `NO_NUMBERS_FOR_THIS_LENS` or `CHECK_UNAVAILABLE`. In the last three the
  photo keeps the selector's single answer.
- `kelvin`, `tintUv`, `neutral`: the white the photo used.
- `singleKelvin`, `singleTintUv`, `singleNeutral`: what the selector's single answer would have been.
- `picks`, `pickKelvinRedBlue`, `middleTargetRedBlue`, `durationMs`, as in 4.82.

## Checked

- Seven of the user's DNGs (lamp, sunrise window, low sun), rendered on a computer by this code: every photo
  is **pixel for pixel** 4.82's `_B_WhiteFix`. 4.82 used 4 threads and this version 8.
- On the same seven, the DNG's white equals the photo's, and the live view, fed the photo's own readings as 8-bit
  frames, lands within 64 K of the photo in five and 145 K in two (low sun, about 4,300 K). The single answer
  already differed by up to about 100 K.
- The 26 pinned M10-R pictures, the meter and the live view of the golden render: unchanged with 8 threads.
- The colour kernel against 4.10 and the noise filter against 4.06, as CI compares them: identical.
- Noise filter alone, 12.5 and 50 MP: the same bytes from 4.84 and from this version at 4 and 8 threads.

## Not verified

- The time saved on the phone. The computer used for these checks has 4 cores, so it cannot show it.
- The live view's 9 answers on the phone. 25 answers took 47 and 58 ms there, so 9 should take about 20 ms.
- The daylight number, as above, and no real M10-R photo of the same scenes exists to compare with.

## Tests

The full list passes: 195 suites, 1,633 tests.

`M10RWhiteFix481Test`, 11 tests: the tests of the second JPEG are gone; new ones cover the live view's 9
questions and the need for one lamp and one daylight calibration. `M10RWhiteFixMenu481Test` is removed with the
switch, and `M10RBacklightViewfinder483Test` checks that the switch is gone from the M10-R screen.

The M10-R golden render job has a third test: a lens registered with two red numbers. Its photo must take the
middle answer, its DNG must carry that white and both numbers, and its live view must agree. The pinned
M10-R pictures use an unregistered lens, so their values do not change, which also checks 8 threads against 4.
