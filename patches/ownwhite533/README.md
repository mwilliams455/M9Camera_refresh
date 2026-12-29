# OWNWHITE533: a lens through which the phone misreads the light (5.33)

In a lens setup outdoors, two of three lenses matched. The third was refused each time with "The light changed between the photos". The light had not changed. The phone's automatic white balance read it very
differently through that lens: the viewfinder showed about 5,100 K on grass, and 6,850 K or more through the other lenses.

## What was wrong

A comparison finds six numbers for the colours and the step from the lens's automatic white to the reference's. A step of more than 15 % counted as another light, and the match was thrown away. But the colours are compared by
their difference from white, whatever the phone took for white, so the step says nothing against them.

Measured with RAW photos of two cameras that show the same colour card, the second camera's white deliberately misread:

| Misread by | Daylight, difference left on the card | Lamp |
|---|---|---|
| nothing | 1.18 | 1.41 |
| red 10 %, blue 13 % | 1.19 | 1.41 |
| red 19 %, blue 24 % | 1.19 | 1.41 |
| red 32 %, blue 40 % | 1.20 | 1.40 |
| the other way, 19 % and 24 % | 1.17 | 1.41 |

Without a match it is 3.33 in daylight and 4.89 under the lamp. (The percentages are natural logarithms.)

## What it does now

- **The colours count, however the lens reads the light.** A step of up to 50 % is accepted. Daylight and a household lamp are farther apart than that, so photos taken in those two are still refused.
- **The white is evened out up to 15 %, as before.** Beyond that it is left alone: one scene cannot tell whether the phone always misreads the light through this lens or only did so here, and a wrong step would tint every other
  photo. Automatic white balance on that lens then stays what the phone makes of it. A fixed white balance, such as Daylight, matches the reference.
- **The answer says so**, in the setup under the lens it concerns and in a match by hand with the percentage.
- **The comparison is repeated with the white it found.** The conversion from RAW to colour that a phone's maker provides depends on the light. On a camera whose two conversions differ much, a light misread as strongly as here moves
  colours by 2.7 on average. The test phone's are the same, so nothing changes there.
- That the light is steady during a setup is checked as before, by photographing the reference first and last (4 %).

In M10-R mode, automatic white balance on a lens that was matched to a measured one comes from the RAW itself in the kind of light it was matched in, so it does not follow the phone's misreading. M9 and Monochrom start from the
phone's white.

**Send the last setup's numbers** holds the measured step as `whiteApart533`, also where it was not used. `whiteRed` and `whiteBlue` remain what photos get, so earlier versions read a match of this one correctly.

## Checks

- `OwnWhite533Test` (8): the six numbers and the pictures of the colours for ten misreadings, on two made-up phones, in daylight and lamp light; which steps are taken and what is reported; photos, a fixed white balance, two lights, a
  shared match, and light that really is another one.
- `LensSetup530Test` (21), `LensSetupScreen530Test` (12), `LensMatchFeedback526Test` (7), `LensMatchSession526Test` (14): a whole setup in which one lens misreads the light, and the words.
- 2,298 unit tests in one process, as CI runs them.
- Reference pictures: 138 of 143 are the same bit for bit. The other five are the `even527` cases, three in M9 and Monochrom and two in M10-R: a matched lens whose white is evened out. Repeating the comparison finds that white more
  exactly (to 0.0002 instead of 0.0004). Averaged over 9 by 9 pixels no value moved by 1 of 255.
- 35 faults planted one at a time in the new code, each of which made a test fail.

## Limits

- **Not tried on a phone.** The cause was read from a recording of the setup; no RAW of that lens was at hand.
- The table comes from two different cameras, not from two lenses of one phone.
- On such a lens, automatic white balance in M9 mode and Monochrom can still look colder or warmer than on the others.
- A match by hand cannot tell a misread light from one that changed a little between the two photos. The colours are kept either way.
