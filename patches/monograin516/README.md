# M9Cam 5.16 · Softer grain in Monochrom photos, with a switch

Based on 5.15. Version code 27529. The finished Monochrom JPEG, and only with **Softer grain** switched on. It is off: grain is a matter
of taste, and part of what a black-and-white photo is liked for. RAW files, the viewfinder, M9 and M10-R photos are not touched.

## Why

Monochrom photos carry more light-dark grain than M9 photos of the same scenes. Spread in 8-bit levels in the calmest parts, by size from
single pixels up (each size twice the one before):

| | finest | | | |
|---|---|---|---|---|
| Monochrom, sofa, lamp light, 50 MP | 2.27 | 1.54 | 1.09 | 0.59 |
| M9 photo of it, in grey | 1.19 | 1.00 | 0.86 | 0.59 |
| Monochrom, dark window, 12 MP | 9.61 | 4.52 | 2.61 | 1.36 |
| M9 photo of it, in grey | 5.08 | 1.89 | 1.02 | 0.61 |

Three strengths were tried on finished photos and shown side by side. The gentlest was chosen: skin looks calmer and keeps its bite. The
strongest made skin look like plastic. None was compared with a real M Monochrom's grain, so this is a preference, not a measured match.

## What the switch does (`MONOGRAIN516`)

One step on the finished picture (`cpp/monograin516/monoGrain516.h`), before the JPEG is started. It is not Leica firmware arithmetic.

1. The picture is taken apart into four sizes of grain. 60, 60, 65 and 75 percent of them stay, finest first.
2. **How strong the grain is comes from the picture itself**, per brightness. No camera, lens or ISO table, so it fits any phone.
3. Only places whose mix of sizes is grain's are asked. In the photos looked at, grain's second size has 0.4 to 0.5 of the finest
   one's energy at 50 MP and 0.1 to 0.25 at 12 MP; real texture has about as much as the finest. And grain is even, so where a brightness is much busier in one place
   than in another, the calmest places speak. That holds for all four sizes.
4. Where a pixel's surroundings are busier than the grain, it is detail and stays.
5. A lone dot in a calm place (a faulty sensor pixel, or a grain far above the rest) counts as grain. In the first trial it was taken for detail, and
   stood out once the grain around it was softer.

Toned photos are recognised by their tone, softened by brightness, and toned again exactly as the renderer does it. A picture that is not
grey or in one of the six tones is refused and saved as it was. Grain below half a level is not seen and is left alone.

## Result

| | before, finest first | after |
|---|---|---|
| sofa, 50 MP | 2.27 1.54 1.09 0.59 | 1.43 1.01 0.76 0.46 |
| portrait, 50 MP | 2.60 1.73 1.22 0.64 | 1.63 1.13 0.85 0.49 |
| dark window, 12 MP | 9.61 4.52 2.61 1.36 | 5.95 2.90 1.81 1.04 |
| toys by a window, 12 MP | 5.68 2.04 0.80 0.36 | 3.53 1.30 0.55 0.29 |

With known grain added to other photos, strong edges keep 98 to 100 percent, clear detail 81 to 97, light texture 63 to 87 and the faintest
63 to 67. One almost flat photo kept 68 of its clear detail. These are low estimates: a photo's own grain counts as its detail here.
Of 19,500 dots put into calm places of four photos, 0.2 percent were left standing out, against 1.6 with the first setting. Dots right beside a
strong edge are left as they are: the step cannot tell them from part of it.

**Limits.** The faintest texture goes with the grain. Texture as fine as the pixels, equally strong all over the photo, cannot be told from grain and
is softened like it, by about a third. A star or a spark no larger than a sensor dot, alone in a dark calm sky, is softened like the grain too.

**Time.** 0.5 to 0.6 s at 50 MP on four cores of a server. Not measured on a phone: `ms` in the photo's record says. Nothing is added while off.

## Switch and record

**Softer grain** (`pref_mono_soft_grain516`) in Monochrom's image settings, below contrast, sharpness and toning. One setting for every
lens, frozen with the photo. The photo's JSON has `monoGrain516`: `OFF`, `SOFTENED`, `NO_VISIBLE_GRAIN`, `UNAVAILABLE` or `FAILED`, with
the grain measured. If the step cannot run, the photo is saved as it was.

## Checks

- `host/`: made-up pictures with known grain, edges, texture, dots and every tone, on x86, under the address, undefined-behaviour and thread
  checkers, and as ARM64 code. All four make the same pictures to the last bit.
- `MonoGrain516Test`: the switch, its menu, the place in the renderer, the tones, and a photo that survives a missing library.
- The golden renders: every earlier picture is unchanged, also after the step with the switch off. Two new pins hold the result.
