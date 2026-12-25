# M9Cam 5.02 · No wait when focus is already right, and quicker M10-R photos at higher ISO

Based on 5.01. Version code 27515. No new switches.

## 1. The focus wait (`FOCUSSTEADY502`), all three modes

At the press the app asks the camera to hold its focus and waits for the answer, 0.1 s at most. In the six photos with
records so far (4.94 and 5.00, test phone Xiaomi 15 Ultra, main camera, 50 MP) that wait cost 70 to 130 ms. All six were
already in focus with a lens that stood still, and in the three of 5.00 the lens stood in the same place in the photo as
at the press.

The camera is still asked to hold its focus, before the photo. Only the wait for its answer is left out, and only when all
of this holds. Otherwise the shutter waits exactly as in 5.01.

| Sign | Why |
|---|---|
| Continuous focus, one camera | Other modes answer in another way |
| At least 3 viewfinder frames over 0.3 s or more: in focus, lens stationary, position within 0.02 dioptres | The lens is at rest, not passing by |
| The newest of them was exposed at most 0.7 s before the press | At 50 MP a frame's record arrives 0.3 to 0.5 s after the frame |
| No focus command (tap, tracking, release after a photo) that those frames might not show yet | The lens may be about to move |
| The subject to focus on has not moved by half of itself since | It may be nearer or further away now |
| Exposure settled | The camera may want its own sequence first |
| The gyro says the phone turned 2 degrees at most since the newest frame | A new view may need new focus |

`GyroTurn502` keeps the last two seconds of the gyro, whatever its rate. If its samples have a gap, the shutter waits.

**Monochrom** clears the viewfinder's requests before it takes the photo, and the one that holds the focus can be among
them: in the 5.00 photo the camera was searching again during the exposure (focus state 1, lens moving). When the wait is
left out, Monochrom's photo therefore carries the command to hold focus itself.

**Known limit:** walking or leaning towards the subject without turning the phone is not noticed until the focus itself
reacts. The camera is still told to hold the focus it had.

In the photo's JSON, `shutter494.focusSteady502` has the answer (`steady`, or the first reason to wait), how many frames
over how long, how old the newest was, and how far the phone turned. `focusWaitEnded` is `notNeeded502` when nothing was
waited for. `lensPositionAtPress` and `lensPositionInPhoto` show whether the lens really stayed.

## 2. The M10-R noise step (`M10RTILES502`)

The step's rules do not change. At ISO 1250 it took 1.0 s of a 1.9 s render in 5.00 at 50 MP, because the colour noise filter
only starts to work at higher ISO.

- The picture is filtered in tiles of 512 x 512 pixels instead of bands of 64 rows. A band filtered 97 rows to get 64.
  Working memory for eight threads falls from 59 MB to about 25 MB.
- A tile too dark for the colour filter to act leaves that filter out: its strength there is zero.
- The running sums of two or three planes go side by side, and the noise is measured in whole numbers.

**Not every bit is the same any more.** Running sums now start at the edge of a tile, so a value can differ in its last
bit before it is rounded to a pixel. In 900 made-up pictures two colour values came out one level of 255 different. In
seven of the test phone's photos, each at two added noise levels, none of 2.1 billion values did.

On the build computer (50 MP, 4 threads): 891 ms to between 513 and 660 ms with the colour filter, 434 ms to between 263 and
300 ms without. The phone's own saving is not measured yet.

In the photo's JSON, `detail4A.tiles502` and `tilesWithColourFiltered502` count the tiles.

## Tests

- `FocusSteady502Test` runs the app's own shutter in all three modes: a steady lens needs no wait, the hold command still
  goes first, nothing else in the request changes, and each sign that fails means waiting as before.
  `GyroTurn502Test` and `GyroSamples502Test`: the angle at gyro rates from 50 to 2000 a second, gaps, and samples during a
  photo. `FocusTrackingAfTest`: tracking's focus command counts.
- `host/exact502.cpp` compares the noise step with its plain definition `noiseReduce()`: the same noise measurement, no
  value more than one level off, and at most one in ten million off at all. It also runs under the address, undefined
  behaviour and thread checkers and on ARM64.
- The comparison of 4.90 (`m10rruns490`) leaves out its noise lines from 5.02 on, as those two values differ there. The
  demosaic, RAW, colour and picture lines must still be identical.
- The golden render checks that the noise step ran in tiles, and that every M10-R picture keeps its pinned pixels.
- 35 deliberate faults in the shutter change and 21 in the noise step each fail these tests.

## Expected, not measured

Press to exposure about 0.1 s sooner when focus is already right. M10-R photos at higher ISO about half a second sooner.
