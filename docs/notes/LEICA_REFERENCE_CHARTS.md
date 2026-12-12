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
