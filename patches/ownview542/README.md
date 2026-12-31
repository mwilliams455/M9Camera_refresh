# OWNVIEW542: viewfinder pictures belong to the lens that took them, and a photograph waits for the first light reading (5.42)

Two faults that showed in photographs taken right after a lens change, both in M9 mode. Neither depends on the maker or model.

## 1. The picture kept for the comparison could be the next lens's

To tell which half of a match the kept light needs, the app compares a small viewfinder picture of the lens before with one of the lens now (`SAMEVIEW537`). It took the name of the lens from the camera's latest report. But the viewfinder shows a frame before the camera has reported on it: 0.13 s earlier at 12 MP on the phone used here, 0.27 to 0.46 s at 50 MP. A picture read back in that time after a lens change was the new lens's, kept under the old one's name. The new lens was then compared with itself in another position, found not alike enough, and the comparison decided nothing.

In seven photographs from one kitchen the recorded likeness was .42 to .68. Assuming the swap, the same comparison computed from the RAW files comes within .02 on average. With the true picture it is .94 to .99, and .90 is needed.

**Now a picture is only handed on once its lens is known** (`M9OwnView542`): it waits for the report on that very frame, found by its time stamp, and takes lens, tone curves and matrix from it. Where reports never match, because a phone stamps the two with different clocks, a picture counts if the same lens has been in use for a second before it was taken and still is. Everything else is dropped; a new one is made within half a second.

**The small pictures are averages now.** They were single points out of the viewfinder, so a thread or a grain could decide a place. The frame is drawn once more at 512 x 384 and halved twice by the graphics chip, which gives the average of 4 x 4 points. On the same scenes that raises the likeness of a lens's picture with the main camera's from .90 to .92 up to .95 to .98. This happens only while a picture is wanted. Where a graphics chip refuses, single points serve as before. The two estimates for M9 Auto's live white are still made from the single points they were tuned on.

A photograph's record tells how the pictures were assigned: `views542`.

## 2. A photograph taken before the meter's first reading

The M9's meter reads the viewfinder, so right after a lens change it has nothing to say yet. A photograph taken then had the phone's own exposure: half a stop brighter than its neighbours in one kitchen, 2 of 39 M9 photographs on hand.

**Now such a photograph waits for the first reading** (`FirstReading542`), for one second at most, and is taken as before if none comes. It only waits within three seconds of the first viewfinder frame, not with a manual ISO or shutter speed, a held exposure, a tapped subject or a bracket. After two waits in vain no photograph waits any more until a reading has come, so a phone whose viewfinder cannot be read does not get a slower shutter. Monochrom does the same when it uses the M9's meter (a test switch, off by default). M10-R mode follows the phone's exposure and is unchanged.

The record says `firstReadingWait542`: `metered` or `timeLimit`.

## Checks

- The whole suite in one process, as on GitHub: 2,494 tests, no failures. 27 of them are new: `M9OwnView542Test`, `M9AveragedView542Test` and `FirstReading542Test`.
- 65 planted faults, each found by a test. Eight went unnoticed at first: tests were added for six of them, and the time limit was then planted where it takes effect.
- Reference pictures: the 70 of M9 and Monochrom mode and the 78 of M10-R mode are unchanged.
- The averaging was run on a software graphics chip (Mesa) with the same calls as in the app: averages of 4 x 4 points within 2 of 255, no errors.

## Limits

- **Not tried on a phone.** That the pictures were swapped was worked out from the recorded likeness and the code, not seen directly.
- M9 Auto's live white (`M9LampWhite419`, `M9AutoWhite424`) names its lens by the latest report too, so for one reading right after a change it can carry the lens before. That is as it was, and unchanged here.
- Each lens still meters its own view. Photographs of one scene through different lenses can differ in brightness.
