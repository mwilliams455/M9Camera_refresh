# WB gain producer and coherent signal-domain replay

21 September 2026. **The controller's gain normalization is recovered. The
physical-white phone adaptation is rejected; no new APK or application change.**
This follows `CENSORED_CHROMA_AND_WB.md` and keeps its negative results intact.
Auto exposure remains unresolved and deferred.

## What is now established

Canonical BF547 is a raw image with runtime address = file offset + 0x20000,
SHA-256 `f044097bc9ce0deba129f593321aeb20d30c5c2e7b8c3074e44717e7765c66bd`.
The fresh extraction is from the same hash-verified M9 1.216 firmware as the
BF561 WB evidence. The new excerpts are in `evidence_wb_producer/`.

1. `0xa98d4` averages four measured triples and forms green-relative reciprocal
   R/B gains using integer division. It checks measurement ranges and writes
   status at packet+0x1d. This is the measured-WB branch, not the automatic
   estimator.
2. `0xab588` obtains R/B gains from the selected estimate/calibration inputs.
   At `0xab714` it bounds those preliminary gains above, and if either is below
   Q14 unity, multiplies all three by `floor(2^28 / min(Rgain, Bgain))` in Q14.
   Otherwise the multiplier and green gain are 0x4000. The resulting gains
   have a lower bound of 0x4000 before being narrowed to packet halfwords.
3. Dispatch at `0xaba68` selects the measured, preset, temperature or automatic
   path. The automatic path calls `0xab7bc`, which reaches `0xab588` at
   `0xaba2c`. The common tail at `0xabb36` snaps packet values **0x3fff and
   0x4001 to 0x4000**. This explains the BF561 routine's exact-unity contract.
4. In the capture setup, `0xb01fa` copies packet gains into capture-record
   fields +0xac/+0xb4/+0xbc, relative to the object at capture+0x360.
   `0x39f74` copies those fields back to the processing packet at
   capture+0x12c, offsets +0x0f/+0x11/+0x13, and hands it to `0x6d0a0`.
   The previously recovered BF561 `SetStructParameter` consumes those same
   three offsets into context+0x230/+0x232/+0x234, then `Run` passes them to WB.
   This is a static field/call trace, not a live interprocessor packet capture.

`wb_gain_contract.cpp` models the bounded normalizer tail and common snap;
`wb_gain_contract.py` independently checks **381,799 gain pairs/triples** with
NumPy integer arithmetic. In the **326,853** cases without signed-product
overflow or zero packet gains, every result has an exact unity member and all
gains are at least unity. It also retains the awkward out-of-range behaviour:
the observed cap at 65536 followed by uint16 narrowing produces zero in 54,943
tested cases; three further cases are excluded for overflowing products.
Those are not valid phone fallbacks. The phone probe rejects unsupported
ratios/products instead of transplanting them. No firmware execution, complete
automatic-WB estimator or universal sensor-gain range is claimed.

`LUTS/WBPARAM` was located and hashed (20,008 bytes, SHA-256
`8f2075372d16c021b12a898195ccc9623c19c13715ee0309c8e8be76f7ad6911`).
Its full format is not decoded or substituted into the phone's colour pipeline.

### Pedestal attribution correction

The earlier note called the WB pedestal `frame+0x7c`. That was incorrect:
`Run` reloads P5 from FP-0x40 at `0xff61022c`, so the WB call reads
**context+0x7c**. Its sample pointer still comes from **frame+0x34** via P0.
Frame+0x7c is a separate geometric field. `Init` zeroes context+0x78 through
+0x1db, covering the pedestal, but a complete audit of subsequent writes is
not claimed. The phone's zero pedestal is an explicit adaptation of its
already black-subtracted input, not a recovered M9 black-calibration value.

## Coherent phone test

The failing RAW has neutral `[0.41796875, 1, 0.6435546875]`. Using the recovered
Q14 normalization rule gives the phone probe gains **[39199, 16384, 25458]**.
The ideal unquantized gain ratios already have green as their minimum; the
normalizer adds no common gain. This closes the ambiguity for this capture,
without claiming that an M9 estimator would produce these smartphone gains.

`wb_mapping_replay.py` runs two explicitly named domains:

- **Stored-buffer control:** quantize NORM030 directly to 14 bits, apply WB
  with floor and clamp, then run native green, fixed ISO160 Sharp, Co=2 carrier
  and R/B reconstruction. Undo the quantized WB for the existing colour code.
- **Physical-white probe:** first restore NORM030's representation scale
  (1.6105431518598052), defining black-subtracted physical white as 16383.
  Run the same WB and reconstruction, then undo WB and representation scale
  before returning to the existing downstream pipeline.

Both clamp the input to the legal 14-bit interval. They apply the WB limit
before green and R/B consistently, unlike the earlier producer-only cap.
The green/Sharp algorithm and ISO bank remain unchanged, but their **input
domain changes**: green samples are therefore not required or claimed to
match H. The physical probe changes 11,686,417 green output samples; the
stored control changes 94,703, mostly from quantization and highlight limits.
Neither reuses H's noise variance model across this nonlinear change; their
noise guard is off. H retains its recorded live profile as the control.

This is a phone-domain experiment. The M9's sensor black/white calibration and
shading-to-WB headroom contract are still not recovered. A common numeric
14-bit cap alone does not prove that mapping physical phone white to it is
the original M9 signal mapping.

## Same photograph and falsification

All replays keep the exact RAW, source colour, SAT2, curve02 and recorded
render gain 1.4142135623730951. No new metering or exposure adjustment.

| Replay | Diagnostic pink pixels | Change from H |
| --- | ---: | ---: |
| Current H | 174,776 | — |
| Stored-buffer WB | 147,320 | −15.7% |
| Physical-white WB | 54,096 | −69.0% |

The diagnostic remains pre-JPEG `min(R,B)-G > 15` and RGB sum >300. It is a
foliage-specific aid, not a hue mask used in processing or an accuracy score
on real magenta subjects. Original-resolution crops show substantial remaining
fringes even in the stronger probe.

The same 1,536 fixtures include all four CFAs, two edge/line geometries, four
blur widths, twelve neutral/coloured/clipped backgrounds and four subjects.
The **original fixed-green R/B oracle is retained**. Since this experiment
changes the green input domain, a second reference compares the full output to
the known, optically blurred scene after physical per-channel white clipping.
This reference does not model desired native sharpening, but it exposes colour
loss without depending on the old green output. Both references and every case
are retained, using the same strict 1e-12 comparison tolerance.

| Probe / metric | Cases worse than D | Largest RMS increase |
| --- | ---: | ---: |
| Stored / original fixed-green R/B | 274 | 0.00002245 |
| Stored / known-scene RGB | 313 | 0.00001850 |
| Physical / original fixed-green R/B | 826 | 0.09919630 |
| Physical / known-scene RGB | 838 | 0.09394100 |

Stored-domain regressions are tiny but recorded, and its photographic cleanup
is insufficient. Physical-domain failures are substantial. For example, RGGB
magenta fine lines against severely clipped white, with blur sigma 0.5, rise
from known-scene RGB RMS **0.02684822 to 0.12078922**. Against a bright magenta
background, one fine-line R/B case rises from **0.00019787 to 0.15060075**.
Thus the physical-white cap is rejected even when WB, green and R/B are moved
together. It is not rescued by changing the oracle or checking foliage alone.

## Consequence for the next correction

The gain-normalization gap is now closed for this experiment. Do not spend
another pass on arbitrary gain normalization or promote the physical-white
cap as a fix. The unresolved requirement is reconstructing clipped edges while
preserving genuine colour and the chosen sharpness behaviour. A successful
replacement must improve those specific counterexamples as well as the RAW.
No five-RAW promotion, phone build or performance tuning is justified for these
already insufficient/rejected candidates. The current app and draft PR status
are unchanged; this commit adds research evidence only.

```bash
python3 research/detail1a/wb_gain_contract.py \
  --firmware /absolute/path/m9-1_216.decrypted.upd \
  --objdump /absolute/path/bfin-capable-objdump \
  --out /absolute/path/wb_gain_contract
python3 research/detail1a/wb_mapping_replay.py \
  --raw /absolute/path/IMG_20260921_164710_1790005630040_00.dng \
  --assembled /absolute/path/to/frozen/PhotonCamera \
  --header /absolute/path/m9_sharp_fulliso_bank.h \
  --out /absolute/path/wb_mapping
```

## Preset and Kelvin white balance (11 December 2026)

Traced in BF547 with a Blackfin objdump; `wb_preset_kelvin_trace.py` re-derives every number
below from a hash-verified decrypted 1.216 image and writes nothing from it to the repository.

**Formula.** The dispatch at `0xaba68` reads mode from packet+0x19. Mode 1 is a preset: the index
at packet+0x1b (0-6) selects one of seven jump targets (table at `0xf10a4`), each loading two
16-bit *positions* from the parameter object; mode 3 is a Kelvin value: the index at packet+0x1a
loads its two positions from two 64-entry tables. Both then call `0xab588`, which is a per-channel
straight line through the camera's two **reference whites**:

    R/G = rb + (vR - 185) * (ra - rb) / (300 - 185)
    B/G = bb + (vB - 149) * (ba - bb) / (280 - 149)        (Q12, then gain = 2^26 / value)

`ra, ba` and `rb, bb` are this camera's own raw R/G and B/G under two reference lights, read from
a 16-byte record at object+0x42f0 (`0xafeca` loads it from the camera's stored record; if that
fails `0xabd08` writes a fallback). The positions and the 300/185/280/149 reference positions are
constants written by `0xabd78` into object+0x4300; they do not come from `LUTS/WBPARAM`, whose
7-entry table (see `docs/notes/M9_LENSTIP_2009_SAMPLES.md`) is not read on this path.

**Positions.** Tungsten (116, 114), Fluorescent 1 (214, 142), Flash (271, 245), Daylight (276, 236),
Fluorescent 2 (305, 230), Cloudy (295, 268), Shade (308, 292). Kelvin: 63 menu steps,
2000 K (-71, 55) ... 2800 K (109, 111), 4000 K (220, 176), 5400 K (274, 233), 5600 K (279, 240),
7400 K (308, 290), 13100 K (337, 364). On the camera each preset therefore equals a Kelvin setting:
Tungsten about 2850 K, Daylight about 5500 K, Cloudy about 6450 K, Shade about 7500 K.

**Check against real cameras.** With these positions, one straight line per channel reproduces all
seven presets of the darktable M9 (largest error 0.00013 in R/G or B/G) and the three presets of the
2009 LensTip M9 on pre-release firmware 0.922 (0.0002). The two cameras differ only in their
reference whites, so preset gains are per camera by design:

| Reference whites (R/G, B/G) | Light a (300, 280) | Light b (185, 149) |
| --- | --- | --- |
| Firmware fallback record | 0.446, 0.806 | 0.627, 0.528 |
| darktable camera (fitted) | 0.458, 0.824 | 0.645, 0.554 |
| 2009 LensTip camera (fitted) | 0.433, 0.812 | 0.608, 0.535 |

Through the M9 DNG matrices, the fallback record's two lights read 6160 K and 3423 K (Duv +0.005).

**What the app does now.** Presets come from the darktable camera, so they are exactly one real
M9 (within the two cameras' spread; the fallback record would move them by Duv +0.0035, a* +2 to +3
on a grey). Kelvin settings use the Planckian locus at the label. On the camera, the same label
means a different light: through each sensor and the DNG matrices, 5000 K reads 4655-4886 K and
13100 K reads 9902-10427 K, with Duv +0.003 to +0.008. A grey the M9 would render neutral at a given
setting comes out of the app about b* +5 (a* -1 to -5) at 4000 K and above; below 3500 K the
difference is within 3 units. No application change in this commit.

## Auto white balance: final limit, and the phone's tint (11 December 2026)

`wb_preset_kelvin_trace.py` (report schema v2) now also checks the last part of the auto white
routine `0xab7bc`. The estimation stages before it (`0xa9af4` to `0xab1e8`) are traced in
"Auto white balance: the estimator" below.

**Blend.** The estimate is a position pair on the same scale as the presets. It is blended, by a
percentage weight, with the mean position of the blocks outside every light zone, and may move at
most 90 positions in R and 50 in B towards it. This is stage 11's pull (see "Auto white balance:
the estimator" below).

*Corrected 30 December 2026.* This passage used to say that the estimate is blended with the
previous frame's. It is not. The routine reads the estimate from state +0x14a/+0x14c, the weight
from +0x160 and the outside blocks' mean from +0xd8/+0xf4. It works out all of them from the current
picture before the blend (`0xaaf64`, `0xab1e8`, `0xaa368`). So this routine carries no white from
one picture to the next. Nor does it look at the lens.

**Clamp (`0xab3f0`).** Six halfwords at block+0x1dc, copied into the auto white state at +0x152,
define a polyline (0, 210) -> (150, 125) -> (230, 0). An estimate below it is pushed back onto it,
then `0xab588` turns the position into gains as for a preset:
- warmer than R position 150 and below B 125: set to the corner (150, 125);
- warmer than 150 and below the first segment: R moved onto the segment;
- cooler than 150 and below the second segment: B raised onto the segment;
- anything else unchanged.

Through the darktable camera and the M9 DNG matrices:

| Point | Light |
| --- | --- |
| (0, 210) | 2235 K, Duv -0.024 |
| (150, 125), the corner | 3016 K, Duv +0.001 |
| (230, 0) | 3357 K, Duv +0.033 |

So the M9's auto white can never choose a light warmer than about 3000 K. Under a 2800 K lamp
this floor alone leaves about 26 mired of warmth; the real M9 tungsten chart shows about 50, so
the estimation stage under-corrects as well. The green-side segment only stops very green
estimates between about 3000 and 3400 K (it allows Duv +0.004 at 3050 K, +0.011 at 3130 K,
+0.03 at 3350 K). Nothing limits tint above about 3400 K, and nothing limits magenta at all.

**The test phone's tint.** The 4.19 lamp-white grey estimate, read from the RAW and converted
through the phone's own published colour calibration, gives:

| Photos | Grey estimate | Phone's own auto white |
| --- | --- | --- |
| Three lamp-lit room photos | 3243-3375 K, Duv +0.0205 to +0.0207 | 3527-3685 K, Duv +0.017 to +0.021 |
| Mixed window and lamp light | 4520 K, Duv +0.023 | 4990 K, Duv +0.024 |
| Window daylight | 7585 K, Duv +0.037 | 7854 K, Duv +0.035 |

The same estimator on the 11 real M9 RAWs, through the M9 DNG matrices, gives Duv -0.003 to
+0.006, and the M9's own chosen whites -0.001 to +0.003. Real daylight and lamps sit within
about 0.005 of Duv 0.

So this phone's published calibration reads ordinary light about Duv +0.02 to +0.04 too green.
That is about +60 to +110 on Lightroom's tint scale; the user needed about +69 in Lightroom on
an earlier room photo. The phone's own auto white agrees with the room's greys in tint within
about 0.004, so the auto white neutral is not the source.

Presets and Kelvin values are hit hardest, because the app turns their light into gains through
that same calibration. Under the room lamps, a Kelvin 3300 white leaves a grey at about
a* -14, b* +27 (yellow-green). With the phone's tint offset removed it would be about a* -1,
b* +1.

The M9's clamp would not fix this. Above about 3400 K it never limits tint, and the phone's
error is in its calibration, not in where its auto white lands.

The user's colour meter read the same room at 2750 K, while the phone's calibration puts it at
3240-3380 K. If the meter is right, the calibration is also off by about 60-80 mired in colour
temperature. A tint correction alone could not detect or fix that.

## Auto white balance: the estimator (11 December 2026)

`wb_auto_estimator.py` (report schema `m9.wb_auto_estimator.v1`) models the eleven estimation
stages of `0xab7bc` and the steps after them, rebuilding every table from the user's own firmware
file. The caller (`0xaba68`, mode 0) passes 600 blocks of camera R, G, B means.

**Stages.**

1. `0xa9af4`: a block is left out if any channel is at or below a dark threshold (100, 300 or 500
   by an exposure index) or above 13499.
2. `0xa9c14`: each block's R/G and B/G become a position on the preset scale, through the camera's
   two reference whites (the same line `0xab588` uses for presets).
3. `0xa9ef4`: a zone map at block+0x208 (50 R bins, 325 cells) gives each block a class.
   Along the locus: 1 lamp (about 2600-3200 K), 6 (3500-5000 K, with Daylight, Flash and
   Fluorescent 2), 8 (6000-11000 K, Cloudy and Shade), 11 (12500 K), 13 (2500 K edge). Below the
   locus (green): 3, 4, 5, 7. Above it (blue, magenta): 9, 10, 12. Class 0: outside every zone.
4. `0xaa1a4`: a brightness weight per class from the scene Bv (APEX, 1/256 EV). Normally Bv is a
   value the caller passes (header+0x21, presumably the metered Bv). When a header flag
   (+0x1e) is 1, Bv is Av + Tv - Sv instead, and the difference from header+0x21 is kept for
   step 11. The flag is most likely the flash case (see step 11); this is inferred, not traced.

   | Class | Peak | Rises over | Full to | Gone by | Then |
   | --- | --- | --- | --- | --- | --- |
   | 1 lamp | 50 | -10 to -9 | Bv 2 | Bv 3.5 | -40 to 0 over Bv 7-8.5, -40 above |
   | 3 | 40 | -10 to -9 | 2 | 3.5 | -40 to 0 over 4-5.5, -40 above |
   | 6 | 80 | Bv 6 to 8 | 20 | 21 | 0 |
   | 5, 7 | 40 | -10 to -9 | 2 | 4 | -50 to 0 over 4.5-6.5, -50 above |
   | 8 | 60 | Bv 2.5 to 4.5 | 6 | 9 | 0 |
   | 9 | 40 | -10 to -9 | 1.5 | 3.5 | -40 to 0 over 7-8.5, -40 above |
   | 10 and others | 30 | -10 to -9 | 4.5 | 6.5 | -40 to 0 over 7-8.5, -40 above |

   The last segment is literal: the code computes end - (Bv - b4) x end / (b5 - b4), so the weight
   jumps back to the end value above b5. It reads like a slip for a ramp from 0 to the end value;
   it only matters in very bright scenes, where lamp-type classes are pushed down either way.
   So lamp-coloured blocks count only in dim scenes, and 3500-5000 K blocks only from about Bv 6.
5. `0xaa368` (stage 5 for class 0, then stage 6 for each class): the mean position of a class's
   blocks. With 1-10 blocks it is blended with the class's default position, (10 - n) : n; with
   none, the default. Class 9 always uses its default (290, 360). Defaults: class 1 (115, 120),
   3 (215, 115), 4 (280, 140), 5 (255, 160), 6 (270, 220), 7 (315, 210), 8 (310, 300),
   9 (290, 360), 10 (230, 330).
6. `0xaa5a0`: each class's share of the blocks, in percent.
7. `0xaa7f8`: an area weight from each share: rising to 20 at 35 %, then steeply to 120 at 100 %.
8. `0xaa974`: a fixed mix of the area weights adjusts each weighted class. For example the lamp
   class loses 2 x (8 + 10) + 4 x 9 + 3 x 11 + 4 + 7 and gains 13: blue and cool blocks count
   against lamp light. The 6000-11000 K class gains from 3500-5000 K, green (4) and 12500 K blocks.
9. `0xaab6c`: each class's final weight is its brightness weight plus its area weight and
   adjustment (half the brightness weight when that sum is negative), floored at 0.
10. `0xaaf64`: the estimate is the weighted mean of the class means of classes 1, 3, 5, 6, 7, 8,
    9 and 10. With every weight 0 it is class 6's default, (270, 220).
11. `0xab1e8`: the share of usable blocks outside every zone. From 80 % to 90 % the estimate is
    pulled up to 50 % towards those blocks' mean, by at most 90 (R) and 50 (B) positions.
    When the header flag is 1 (`0xab2b0`), this is replaced by a pull towards the Flash preset
    position (271, 245): 20 % when Av + Tv - Sv is less than 1 EV above header+0x21, rising to
    100 % at 7 EV. Because it pulls towards the Flash preset, this is most likely the flash path.

Then come the clamp `0xab3f0` and `0xab588`, as above. Nothing is carried over from earlier frames.

**Check on real M9 photos.** The 11 real M9 DNGs (firmware 1.176, Bv 4.8-7.9, no flash), cut into
30 x 20 blocks, through the model with the firmware's fallback reference record:

| Photo | M9's own choice | Model | Difference | Grey estimate (4.19) |
| --- | --- | --- | --- | --- |
| yl1000842 | 6994 K | 7009 K | 0 mired | -50 mired |
| yl1000859 | 5613 K | 6141 K | -15 | +21 |
| yl1000862 | 5192 K | 5250 K | -2 | +2 |
| yl1000870 (brick wall) | 4561 K | 6097 K | -55 | +116 |
| yl1000872 | 6349 K | 6613 K | -6 | +84 |
| yl1000876 | 7231 K | 7106 K | +2 | -19 |
| yl1000880 | 7024 K | 6528 K | +11 | +11 |
| yl1000886 | 7181 K | 6811 K | +8 | +14 |
| yl1000887 | 5935 K | 6037 K | -3 | -10 |
| yl1000892 | 7564 K | 7732 K | -3 | -14 |
| yl1000896 | 7205 K | 6986 K | +4 | -22 |

Median miss 4 mired (grey estimate 19), and tint within about 0.004 Duv. So the decode is right in
daylight. The brick wall had 79 % of its blocks outside every zone, just under the 80 % at which
stage 11 starts to pull towards them; at about 25 % pull the model gives (250, 268) against the
M9's (248, 229). A different calibration record or block layout could put that camera over the
threshold; this is not proven.

Not checked: lamp light (no real M9 RAW under lamps is available), flash, and each
camera's own calibration record.

**What a phone port would need.**

1. 30 x 20 block means from the phone's RAW (photo) or its RAW-derived live estimate (as the 4.19
   lamp white already reads).
2. Each block turned into M9 camera R/G and B/G: phone RGB to XYZ through the phone's own
   calibration, then XYZ to M9 RGB through the M9 matrices. The phone's tint error (about +0.02
   Duv on the test phone) moves blocks towards the green classes, which change the weights; the
   4.22 learned lean would have to be removed from the blocks first.
3. Bv from the phone's exposure (ISO, time, aperture). Phones' ISO can be about 1 EV apart, which
   moves the brightness weights.
4. The estimator, then the M9 position turned into a light (through the M9 matrices) and that
   light into the phone's gains, as presets already are.
