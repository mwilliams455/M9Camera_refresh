# Published Leica colour charts checked against the app

These are published photos of colour charts taken with real Leica cameras. Each one was checked here before anyone used it
to judge or change the app's colour. Before using a chart, check two things:

- **Whether it is the camera's own JPEG.** A Lightroom or Camera Raw render shows Adobe's colour, not Leica's. Look for
  `crs:` settings, an Adobe profile name, or a Photoshop history in the file's XMP.
- **What the camera was set to.** Most web copies have their metadata stripped, so the saturation and contrast settings
  are usually unknown.

No chart image is kept in this repository.

## M10-R

| Source | Light | What it is | Usable for colour? |
|---|---|---|---|
| Fstoppers, "There's Something Magical About the Leica M10-R vs Fuji X-T3 and Sony A7R III" (ColorChecker Digital SG) | Indoor, Custom white 4850 K / +11 | Lightroom Classic 9.2.1 render, profile "LEICA M10-R" (`crs:` settings in the XMP) | **No.** 4.17's chart colour correction was fitted to it, and it made the app worse on real M10-R RAW files, so 4.31 removed it. |
| diglloyd blog, 30 Dec 2020, "Leica M10-R white balance tint, sunlight" (SpyderCHECKR) | Midday sun | Adobe Camera Raw screenshot: profile LEICA M10-R, Custom white 5250 K / −10, shown in ProPhoto RGB | **No.** It's an Adobe render, and the site can't be reached from the build environment. |
| fredmiranda.com forum, topic 1808508 (2023): the same ColorChecker Passport scene shot with an M10-R, an M9 and an M10-P | Sunny daylight, chart on a deck railing | Called straight out of camera. The forum stripped the metadata, so the settings can't be checked. | **Only as a pair with the M9 shot** (see below). |
| Shutterbug, "Leica M10-R Camera Review" (ColorChecker Passport beside a piano) | Indoor lamp light, 2 s at f/11, ISO 200, auto white | Camera Raw 12.3 render, saved through Photoshop CC 2018 as Adobe RGB. Settings: Adobe Standard profile with the Adobe Color look, Saturation +2, Vibrance +5, Clarity +3, Exposure +0.20, Highlights −52, Shadows +12. | **No for colour.** One white balance clue, below. |

| foto-now.de, "Leica M10-R" camera test (their standard box scene: Kodak Color Control Patches and Gray Scale, paints, threads) | Studio light, 1/24 s at f/5.6, ISO 100, auto white | **The camera's own JPEG:** creator recorded as firmware 10.20.27.20, no `crs:` settings, Photoshop 21.2 only re-saved it; full 7840 × 5184; EXIF contrast, saturation and sharpness all normal (Standard); Adobe RGB | **No colour references in it:** the Kodak patches, paints and threads have no published colour values, so the scene can't be rendered through the app for comparison. Greys come out neutral with a faint cool-green lean (a* −1 to −2.5, b* −1 to −2.4). |

**foto-now grey scale test (12 Dec 2026):**
- **Method:**
  - The Kodak Gray Scale's 20 steps (nominal densities 0.05–1.95) were simulated for M10-R mode from the same phone as
    the other chart tests.
  - Exposure was matched on step M.
  - Each run was compared step by step with the real JPEG.
- **Results:**
  - With no lens flare, no exposure fits: shadows come out 5–8 L darker than the real JPEG.
  - With 2–3% flare, typical for a lit box like this with a semi-gloss grey scale, the whole scale matches within about
    2 L (RMS 1.8–2.0).
  - Greys are within about 2 a*/b* of the real ones. The real JPEG leans very slightly greener.
- **Conclusion:** M10-R mode's tone and grey balance are consistent with a real M10-R at Standard settings. This agrees
  with the five RAW pairs. The flare level had to be fitted, so a tone difference under about 2 L can't be ruled out.
  Nothing was changed.

**Shutterbug white balance clue:** white balance was left "As Shot", so it is the camera's own auto white choice (EXIF
WhiteBalance 0). Camera Raw reads that as 2450 K, tint −2, and the chart's greys come out neutral to slightly cool
(a* +3 to +4, b* −5 to −10). So under very warm indoor light this M10-R's auto white removed all of the lamp warmth. The
M9 doesn't do that: it leaves warmth below about 3000 K.

That is one photo, and the temperature is Adobe's reading of the M10-R sensor. M10-R mode uses the phone's own white, and
under lamps the phone leaves some warmth. M10-R mode may therefore come out slightly warmer under lamps than a real M10-R.
Nothing has been changed on this evidence.

## M9

| Source | Light | What it is | Usable for colour? |
|---|---|---|---|
| ephotozine, "Leica M9 Digital Rangefinder Review" (two charts) | Tungsten and fluorescent | Camera JPEGs from the review | Yes. It was used for 4.16–4.23. |
| LeicaRumors, 11 Apr 2012, M9 vs Fuji X-Pro1 comparison | Daylight | Camera JPEG | Yes. It was used for 4.18–4.23. |
| Imaging Resource, M9 still life `M9hSLI0160` (firmware 1.176, ISO 160) | Studio light near daylight | The camera's DNG and its own JPEG of the same exposure, with a 24-patch ColorChecker at the front | Yes, the best one: with grey made neutral its RAW through the app's firmware steps gives its JPEG within 0.56 CIEDE2000. Used to judge 5.22 (`patches/m9truelight522`). The photos are copyrighted and not in this repository. |
| Imaging Resource, M9 indoor portrait `M9INBI0160` (ISO 160, Incandescent white) | Household lamps | The camera's DNG and its own JPEG of the same exposure; a person, no chart | Yes, for skin and for the steps after the RAW: with its own white the RAW through the app's M9 steps gives the JPEG within 1.1 CIEDE2000 on average, and within 3.6 with the Tungsten guard. Used for 5.23 (`patches/m9truedefault523`). Copyrighted, not in this repository. |
| fredmiranda.com forum, topic 1808508 (2023), M9 shot of the same scene as the M10-R above | Sunny daylight | Called straight out of camera; metadata stripped; no DNG | Yes, with unknown settings. |

## fredmiranda pair, measured 12 Dec 2026

**Method:**
- Both modes were rendered from the same simulated phone in the same light (D55 fit best).
- Exposure was matched to each real photo on the mid-grey patches.
- Each image was white-balanced on its own greys.
- The 17 colour patches that are unclipped in both photos were compared.

**Results**

| | Saturation, app vs real | Median ΔE00 | Median hue error |
|---|---|---|---|
| M9 mode, Standard saturation | +8% | 4.4 | 3° |
| M9 mode, Medium high saturation | +23% | 5.9 | 6° |
| M10-R mode | +21% | 4.5 | 3° |

- **Both modes are richer than their camera,** and both put blues 6–8° too far towards purple and reds about 6° too far
  towards orange. That part is common to both modes, so it is most likely the shoot or the phone simulation.
- **M10-R mode carries roughly 12% extra saturation.** In the real photos the M9 is 16% more saturated than the M10-R; in
  the app at Standard it is only 6% more. It could be the shooter's M10-R saturation setting, or M10-R mode's step from
  phone colour to M10-R sensor colour. That step is the one the real M10-R RAW files can't check. The M10-R DNG of this
  shot would tell the two apart.
- **Dark skin:**
  - The real M9 renders it at 41°.
  - The app gives 40° without golden browns and about 48° with 4.29's half strength.
  - The other real M9 charts: tungsten 54°, LeicaRumors 65°.
  - The half-strength setting stays as a compromise between them.

Nothing was changed on this pair alone.

## M Monochrom (2012, CCD)

### Vieri Bottazzini, "Colours with the Leica M Monochrom", January 2014

- **Source:** https://www.vieribottazzini.com/2014/01/colours-with-the-leica-m-monochrom.html
- **What it is:** a ColorChecker in diffused daylight from a window. MM_00360 has no filter (ISO 320, 1/8 s, −1/3 EV);
  MM_00361 and MM_00362 use B+W #040 and #090 filters. A Nikon D800E shot of the same chart is included.
- **Processing:** the Monochrom DNGs were developed in Capture One with its Leica M Monochrom "Film Standard" profile.
  A Monochrom DNG holds one grey value per pixel, so software can only change tone, not which colours come out lighter
  or darker. Greys were read relative to the chart's neutral row, so the profile's tone curve drops out.
- **Limits:** one chart, daylight only, 900 px web images, strong light fall-off across the frame (corrected by fitting
  it on the neutral row and the black frame), flare estimated. Results below held within about 2 L* for flare from 0
  to 5%.

### Measured 13 Dec 2026, no-filter shot (MM_00360)

Monochrom mode makes grey from each phone's own eye-brightness (CIE Y) row. App minus real Monochrom, in L*:

| Patch | App − real |
|---|---|
| Blue | −17 |
| Purplish blue | −12 |
| Purple | −5 |
| Blue sky | −4 |
| Yellow | +13 |
| Orange yellow | +14 |
| Yellow green | +12 |
| Bluish green | +9 |
| Foliage | +4 |
| Dark skin / light skin | −2 / +1 |
| Red / orange / moderate red | within 1 |

- **RMS 7.3–8.1 L*.** Blues print much darker and yellows and yellow-greens much lighter than on the real camera, as if
  a light yellow filter were on the lens. Skin, reds and oranges are already close.
- **The KAF-18500 data-sheet model** gets blues and yellows right but makes reds and oranges 5–11 L* too dark, so the
  real sensor and its glass pass more red than the data-sheet curves.
- **A fitted response** (data-sheet curves with red ×3.9 and blue ×1.6; range ×3.2–4.5 and ×1.25–1.8 over the flare
  cases) reaches RMS 3.8 L*, 4.2 with each patch held out. Worst remaining: bluish green +7, green −6, blue −6,
  orange −5.
- **As grey weights on white-balanced X, Y, Z** (sum 1): daylight ≈ 0.20 / 0.41 / 0.40, reproducing the fitted
  response within 0.7 L*. Under illuminant A the fitted response predicts ≈ 0.71 / 0.22 / 0.07: reds, magentas and
  skin 8–10 L* lighter than the app. That is a model extrapolation with no real Monochrom tungsten chart behind it.
  Using the daylight weights under lamps would leave reds about 11 L* too dark against that prediction.
- **Filter shots** (#040, #090) are unused: their transmission curves are not known here.

### Richard Greenstone on Steve Huff's site, May 2013

- **Source:** https://www.stevehuffphoto.com/2013/05/27/color-photography-with-the-leica-m-monochrom-by-richard-greenstone/
- **What it is:** a GretagMacbeth ColorChecker (turned on its side), Kodak grey scale, grey card and Kodak colour
  patches, lit by 5000 K Solux lamps (filtered halogen made to look like daylight). One shot without a filter
  (Greenstone1NormalNoFilter, ISO 320, 1/8 s) and one each through Wratten 25, 58 and 47.
- **Processing:** DNGs opened in Camera Raw without adjustments, then Photoshop; tone only, as above. Web images are
  680 px wide; patches sampled 15 px square. Light fall-off on the grey card is about 5% per 100 px; correcting it or
  not changes results by under 0.2 L*. Lamp modelled as D50 and as a 5000 K black body: results within 0.3 L*.

### Measured 13 Dec 2026, no-filter shot

| Patch | App − real, this chart | App − real, Bottazzini chart |
|---|---|---|
| Blue | −7 | −17 |
| Purplish blue | −7 | −12 |
| Blue flower | −5 | −1 |
| Cyan | −5 | −1 |
| Yellow | +6 | +13 |
| Orange yellow | +5 | +14 |
| Yellow green | +5 | +12 |
| Green | +5 | +1 |
| Bluish green | 0 | +9 |
| Skin, red, moderate red | within 2 | within 2 |

- **Same direction, about half the size:** RMS 4.0–4.3 L* against 7.3–8.1 on the first chart.
- **Cross-check between the two charts** (two-parameter fit on the data-sheet curves):
  - fitted on the Bottazzini chart, predicting this one: RMS 1.7–2.2 (app 4.0–4.1);
  - fitted on this chart, predicting the Bottazzini one: RMS 3.4–4.8 (app 7.1–8.1);
  - fitted on both: red ×2.1–2.3, blue ×0.6–0.8; RMS 3.2–4.3 on the first chart, 1.2–1.4 on this one.
- **Where the charts disagree** (bluish green, green, cyan, blue flower, orange) the joint fit splits the difference.
  Possible causes: the lights, the strong fall-off in the first photo, or differences between ColorChecker batches.
- **Joint fit as grey weights on white-balanced X, Y, Z** (sum 1): D65 0.12 / 0.53 / 0.35; D50 0.21 / 0.53 / 0.27;
  illuminant A 0.61 / 0.34 / 0.06 (model only). The weights depend on the light, so one set cannot serve all scenes.

Nothing was changed on these charts.

## M10-R: how its sensor departs from its own colour matrix (measured 25 and 26 Dec 2026)

- **Sources:** two RAWs of colour charts taken with real M10-Rs by different people. A SpyderCHECKR 48 in sunlight, and a
  ColorChecker Digital SG under LED light of about 5000 K. The photos are their owners' and are not in this repository.
- **Method:** patch means, light fall-off removed with the neutral patches, then Leica's own colour matrices as M10-R
  mode uses them, before any tone curve. Compared with published patch values, not with a reading of these very charts.

| Real M10-R minus true colour | Sunlight chart | LED chart |
|---|---|---|
| Skin and orange, hue / strength | -3.3 degrees / 0% | -2.1 / -7% |
| Red and pink | +1.9 / +3% | -2.1 / -4% |
| Yellow | -1.3 / -8% | +0.7 / +10% |
| Yellow green | -1.9 / -22% | -1.0 / -6% |
| Green | +1.6 / -10% | +2.7 / -14% |
| Cyan | +3.2 / -15% | +8.4 / -12% |
| Blue | +2.8 / -2% | +1.0 / -2% |
| Purple and magenta | +7.1 / +2% | 0.0 / -1% |

- **Same in both:** skin a little redder, greens and cyans quieter by a tenth to a sixth, cyan a little bluer.
- **Contradictory or small:** yellows, purples, reds, blues.
- **Average distance:** 2.6 (CIEDE2000, sunlight colours) and 2.0 (LED); greys alone 1.2 on the LED chart, which is about
  what the method can resolve.
- **Used by** 5.06's M10RSKINLOOK506 (`patches/skinlook506/README.md`), which adds only what both charts agree on.
