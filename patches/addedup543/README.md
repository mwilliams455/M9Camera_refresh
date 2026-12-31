# ADDEDUP543: the tries of a lens match add up, and the owner says which light it is (5.43)

Outdoors a lens match often failed for want of colours, and each new try began from nothing. And whether a match was for daylight or for lamps was told from the colour temperature alone, which refused ordinary light as "mixed" or took a window for a lamp. Neither depends on the maker or model of a phone.

## 1. Tries add up

One view outdoors is mostly greens, greys and blues. The six numbers of a lens need more than that, but they are the same on another day, in front of something else. So a try that did not suffice is now kept (`LensTries543`), with its colours and its own white, and the next one in the same kind of light is worked out together with it. The app says what is still missing: "Saved. Still missing: red, blue."

- A try that leaves little doubt by itself (.5 or less) stands alone, as before.
- Any other gains from the earlier ones: those of the match it replaces and those that wait. Up to four are kept for each lens and light.
- The match in the *other* light is a guide: it is the same lens, and its numbers in daylight and under lamps are usually close. It narrows the answer, but never replaces colours of this light: eight are still needed.
- Tries that contradict the new one are left out. If the light moved between two photos, or they do not show the same thing, nothing is kept.
- The same rug photographed three times counts as one thing, not three.

**Checked with real pairs.** Four pairs of photos of a colour card and what lay around it, by two cameras in daylight, were cut into small parts, without reds and yellows, as outdoors. 200 visits of five tries; the match was judged by another pair of the same cameras. The two cameras differ by 2.7 on average (1 is hardly visible).

| | matched after 1, 2, 3, 4, 5 tries | difference left by the first match | after going on to the fifth try |
|---|---|---|---|
| each try alone, as in 5.42 | 35, 58, 73, 84, 90 % | 1.30 | no gain: a new match replaced the last one |
| added up | 35, 64, 81, 90, 98 % | 1.32 | .82 |

With 60 % of the tries cut like that and the others with all colours, 98 and 99 % matched, and going on to the fifth try left .56 instead of 1.16.

A lamp match as a guide was only tried with a made-up second lens, on five outdoor photos: 83 % matched after the first try instead of 54 %, 99 % instead of 83 % after the second.

**A match can still be rough.** In the same test, 172 first matches with a doubt up to 1 left .35 to .76 of 2.7, and none was worse than no match. 221 with a doubt between 1 and 2 left 1.2 to 2.3, and 40 of them were worse. The limit of 2 stays, because on average they do help and going on soon mends them. But the app now says so ("Still rough. Adding these colours makes it more exact: blue."), offers to go on, and the **Lenses** list shows it too.

Two things were tried and left out: a larger estimate of the scatter for few colours, and holding the numbers back harder. Neither made the matches of these pairs better; the second made them worse.

## 2. Daylight or lamps: brightness, and the owner's word

On one phone winter daylight at a window read as 3,876 K, a room by day as 3,817 and 3,914 K, and the same room under its lamps as 3,540 to 3,565 K. Colour temperature does not tell these apart, and the first three were refused as "mixed light".

- The setup has a switch, **Daylight | Lamp light**. What the app takes the light for is marked; the owner can tap the other half. When it is not clear, the app asks, and the shutter waits for the answer.
- Bright light is daylight: from an exposure value of 9 on (ISO 100). Of 242 public photos by seven phone models brighter than 8 ([HDR+ dataset](https://hdrplusdata.org/)), ten read as warmer than 4,000 K. Darker than that, brightness says nothing.
- When two lenses are matched by hand, the answer has a button "It was lamp light" or "It was daylight", which compares the same photos again as such.
- Nothing is refused as mixed light any more.
- In use, a photo still only knows how warm its light reads. So a match now counts in full where its own light read, and the two blend in between, over at least a fifth of the scale. That holds even if an LED read colder than the sky.

## Also

- A setup in which one lens took no photo could stay at "comparing" for ever. It ends now.
- Undo, Reset and "forget this lens" include the tries that wait.
- The report of a setup and of a match says how many tries it comes from (`tries543`, `earlier543`, `colours543`), whether the other light guided it (`guided543`) and which light it was taken for (`daylight543`).
- Matches made before 5.43 stay as they are. Where their colours were stored with them, the next try adds to those.

## Checks

- 2,530 tests in one process, no failures. New: `LensTries543Test` (23) and `LensSetup543Test` (7).
- 123 faults planted one at a time; the tests notice each of them. Some went unnoticed at first, and tests were added for those.
- The reference pictures of all three modes are unchanged: nothing here touches how a photo is rendered, only which numbers a matched lens gets.
- The screens were drawn and looked at.

Tests that described the refusal of mixed light now describe the question instead: in `LensMatchSession526Test`, `LensSetup530Test` and `LensSetupScreen530Test`. A photo pair with seven colours, which used to be refused unseen, is now compared and kept. `LensMatch526Test` has the new places of the two matches between lamps and daylight.

## Limits

- **Not tried on a phone yet.** The real pairs are a phone and another maker's camera in front of a colour card, cut to resemble an outdoor view. Leaves, water and distance are not in them.
- What does not move and is not too close still works best. Leaves in the wind and things nearer than a metre look different from lens to lens.
- A wrong answer to the question about the light gives a match for the wrong light. It can be made again, or forgotten in **Lenses**.
