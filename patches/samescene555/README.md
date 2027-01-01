# SAMESCENE555: a lens's photo is set by the main camera's photo of the same place (5.55)

Photos from the ultra-wide and the telephotos still came out a little too red or too green next to the main camera's, now one way and now the other.

## The cause

The phone works out the map of each lens's shading anew for every photo, and puts a tint into it that depends on the scene. The main camera's map and the other lens's map do not get the same tint. So the relation between two lenses, which a lens match measures once, is not quite the same from one scene to the next. 5.38 and 5.41 take out how the tint changes across the frame, but not what it does to the frame as a whole.

That part cannot be put right by a number for the lens. Learning it from the scenes before hardly lowered the error either (1.9 to 1.8).

## The change

Photos are compared by eye where they were taken one after the other, and then both RAW files are there:

1. A photo from the lens that the others are matched to is kept as a small picture (1,024 pixels wide) in memory that the phone may take back.
2. When another lens takes a photo of the same place, the two pictures are laid over each other, as in the lens setup.
3. Places that are grey or nearly so in both say how much too strong red and blue are. The middle of them all counts.
4. The photo's own map is corrected by as much. Every white balance, the M9, M9+ and M10-R, the JPEG and the DNG read that map, so all of them have it alike. Green stays, and with it the brightness.

It is only done when

- the lens is matched and keeps the light that the other lens read, on an automatic white of the phone,
- the other photo belongs to the same visit to that lens, is no older than a minute, and was taken in that light,
- neither was lit by a flash that the viewfinder did not have,
- both are whole frames and at least 25 details are found in both,
- there are at least 15 grey places, and two halves of them (like the squares of a chessboard) agree within 1.5 %,
- neither red nor blue would change by more than 7 %.

Otherwise the photo is as before. Further photos with that lens in the same light keep the last answer where they have none of their own.

There is no switch, no number for a phone and no look at its name: every photo is measured by the one before it.

## Measured

30 pairs of photos, ten for each lens, with the newest lens setup. Half of the places in each pair set the correction and the other half judge it, and the other way round. Colour steps (Delta E 76) between what is grey or nearly so in both:

| Lens | before | now | corrected |
|---|---|---|---|
| Ultra-wide | 1.7 | 0.7 | 18 of 20 |
| 72 mm | 0.9 | 0.5 | 18 of 20 |
| 99 mm | 1.4 | 0.8 | 12 of 20 |

"Now" includes those that were left alone. Over all colours together the gain is small (ultra-wide 3.3 to 3.0, telephotos 0.1), because most of that is how the lenses see single colours, which the match looks after.

The app's own code on the RAW files of 18 of these pairs: 16 are corrected, by 0.1 to 4.5 %. One has too little grey and one is not recognised as the same place, both with the 99 mm. Here the comparison takes 0.2 to 0.7 seconds for a photo and 0.1 for the main camera's; a phone will take longer. It is done after the shutter, as part of saving.

What was tried and is no better: counting only things nearer to grey, judging how grey a place is by both photos, a correction that changes across the frame, and the two viewfinder pictures in place of the photos (usable in 6 of 26).

## What it does not do

- The main camera's photo has to come first. An ultra-wide photo taken before it stays as it was.
- The viewfinder does not show the correction.
- Monochrom photos are left out, and so are frames of which only a part was kept when they were taken.
- Two lenses side by side see a near thing from two places. What is near and large may not be recognised, and then nothing is done.

## The record

`sameScene555` beside the map in the photo's JSON: `state`, `step` (red and blue as natural logarithms, taken out of the map), `greyPlaces`, `halvesApart`, `secondsApart` and `elapsedMs`. States other than `LINED_UP` and `LIKE_THE_PHOTO_BEFORE` say why nothing was done.

The map in a DNG of a corrected photo is the corrected one.

## Tests

The whole suite in one process: 2,804 tests. New is `LensSameScene555Test` (36 tests), and `M10RRawSaveTest` has one more: the comparison comes before anything asks for the map. 62 faults planted one at a time in the changed files are all caught. The fixed reference pictures have no matched lens in them and stay as they are.
