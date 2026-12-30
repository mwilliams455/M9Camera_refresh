# KEEPSLIGHT535: a matched telephoto keeps the light that the main camera read (5.35)

Auto white balance looked different on the telephotos, though their colours were matched. The app opens one lens at a time, and the phone judges the light anew from what that lens shows. A telephoto often shows nothing but grass or a rug.

## What was measured

Two screen recordings of the viewfinder, each going through all lenses in one scene:

| | Main, 23 mm | 14 mm | 69 mm | 95 mm |
|---|---|---|---|---|
| Grass by day, temperature shown | 7,250–7,900 K | 7,250–7,550 K | 6,850–7,200 K | 5,100 K |
| Rug under a lamp, temperature shown | 3,700 K | 3,700 K | 3,250 K | 3,200 K |
| Grass: the same grey spots, against the main camera | | | red −8%, blue −12% | red −28%, blue +10% |
| Rug: the same grey spots, against the main camera | | | red +11%, blue −18% | red +12%, blue −2% |

Each lens is off in a different direction in each scene, so no fixed correction helps. The ultra-wide shows more than the main camera and reads the light like it.

## What it does now

When somebody changes to a telephoto, the light is still the same. The main camera has just read it, and the lens's match says which RAW white the telephoto has in that light. Auto uses that white in all three modes, for photos, RAW files and the
viewfinder, and for the presets, which ask how warm the light is. The temperature shown is the main camera's.

- **Which lenses:** any matched lens that shows clearly less than its reference (1.15 times its focal length or more). The light comes from the reference, or from another lens matched to it that is no telephoto. No phone, maker or lens is named
  anywhere. Lenses without a match read the light for themselves, as before.
- **From when:** the telephoto must be opened within a minute of the reading. Going on to a longer telephoto passes the light on.
- **Until when:** as long as the telephoto itself does not say that the light is another one. It is let go when its own reading, for half a second,
  - moves by more than about 50% (a lamp-lit room and daylight are farther apart; what is in view moved it by up to 30%),
  - is more than that away from the light kept, or
  - moves by more than 13% when the main camera's reading is over a minute old.

  Then it goes over to the lens's own reading within a second, so that the viewfinder does not jump.
- **Flash:** a photo with flash does not use a light that was read without.
- **Photos that wait** while lenses are changed keep the light of their own time.

The answers after a lens setup and after a match by hand say so for a telephoto whose white was too far off to be evened out (OWNWHITE533).

`light535` in the photo's JSON holds the white used, the temperature shown, how old the reading was, what the lens read itself and why the light was let go, if it was.

## Checks

- `LensKeepsLight535Test` (24), on two made-up phones, one of them with another maker's sensors: every light, all the ways in which the three modes ask for the white, the change from lamp to daylight and back, chosen whites, flash and torch, the
  app away, matches made and removed, photos that wait, and frames that cannot be read.
- `LensKeepsLight535CameraTest` (2): every frame of the viewfinder is looked at before anything else asks for its white, and none of another session.
- 2,336 unit tests in one process, as CI runs them.
- Reference pictures: all 143 are the same bit for bit. They have no wider lens before the matched one, so no light is kept in them.
- 84 faults planted one at a time in the new code, each of which made a test fail.

## Limits

- **Not tried on a phone.** The figures above come from finished viewfinder pictures; there is no RAW photo of a telephoto yet.
- An app that is opened on a telephoto has no light to keep. That lens then reads the light for itself, as before, until the main camera has been used.
- A telephoto pointed at a place in another light, such as a lamp-lit corner seen from a window seat, keeps the main camera's reading unless the two lights are as different as described above.
- In M9 mode, bright daylight (above about EV 10) is judged by the M9's own estimator from the picture itself, as on the camera, so there the telephoto's picture still has a say.
