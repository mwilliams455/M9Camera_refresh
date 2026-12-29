# LENSSETUP530: one tap matches all lenses (5.30)

**Settings → Lenses** lists the lenses of the phone and what is known about each. **Set up** there opens a full-screen setup: aim at something colourful, tap once, and the app photographs it
with every lens on the back, compares the photos and keeps the matches. Nothing is offered at the first start and nothing changes for those who never open it.

## Why

A match by hand (5.26) takes one visit to the settings and two photos for every lens and every light. That is too much to ask of most people. The comparison itself is the same as before; this
version only does the photographing.

## What happens

1. The camera switches to M9 mode, 12 MP, Auto white balance, no exposure compensation, no torch and continuous focus. What the owner had set is written to the disk first.
2. The viewfinder shows a box: the part of the picture that the longest lens sees. Under it stand the kind of light and whether there seem to be enough colours. The shutter is off in light
   between daylight and lamp light. The distance in the text follows from how close the lenses can focus.
3. After the tap: one photo with the reference, one with each other lens, widest first, and one more with the reference.
4. The photos are compared while the rest are taken. Then the answer is shown: each lens with its colours before and now, or what went wrong. **Done**, **Undo**, or **Try again** for only those that failed.
5. The owner's settings and lens return.

The setup photos are thrown away at the saver; nothing gets into the gallery, whether or not RAW saving is on.

## Which lens is the reference

The one that earlier matches on this phone were made to; otherwise a lens measured for the app; otherwise the lens nearest to a 25 mm view. Lenses measured for the app are never matched. The list is the
app's own list of cameras on the back, without crops of a sensor, cameras that see no colours, and second names for the same lens. No maker or model name is looked at.

## Long and wide lenses

A telephoto sees a small part of what the main camera sees. In a small picture of the whole main camera frame that part has little detail and too few colours. So 1.5 times the telephoto's view is cut out of
the full RAW frame (`LensPicture526.of(…, part, …)`), and for an ultra-wide the same is done to its own frame. If the parts cannot be laid over each other, the whole pictures get their turn.

Measured on one pair of photos, a photo from another camera cropped to a telephoto's view against the phone's main camera. The remaining colour difference was 1.37 with no correction:

| View | Whole reference | Cut reference |
|---|---|---|
| 72 mm, centre | 17 colours, 0.37 | 27 colours, 0.37 |
| 99 mm, centre | 9 colours (the limit is 8), 0.39 | 25 colours, 0.38 |

Off the centre the pictures often could not be laid over each other. That is what the box is for.

## When the light changes

The reference is photographed first and last. If its white moved by more than 4 % between the two, no lens is matched. If the last photo is missing, the others still count.

## Waiting for the camera

A lens gets up to 10 s to open. Its photo is taken once focus, exposure and white have rested for four viewfinder frames and the light meter has settled; after 1.5 s without waiting for the meter, after 4 s in any case. A press
that was turned down is repeated twice. If that brings no photo either, or a photo takes longer than 20 s, the lens is left out and the others go on. Without the first photo of the reference the setup ends.

## Whose photo it is

One of the owner's photos can still be on its way to the saver when a setup starts, and one of the setup's can arrive after it ended. What decides is when a photo was exposed. If a camera's clock cannot be compared with the phone's, a photo is only
taken as the setup's while one is due.

## The owner's settings

They return when the setup ends, is cancelled, when the app is left, and when the app starts again after having been killed. While a setup runs, **Save settings per lens** is off, so that nothing of it is stored for a lens.

This version also corrects a fault from 5.26: with **Save settings per lens** on, changing the lens could bring back an older list of matches. Matches now belong to the phone (`LensSetup530.OF_THE_PHONE`).

## Records

**Send the last setup's numbers** on the Lenses page shares a small file: for each lens the focal length, how long it took to settle, ISO, exposure and focus of the photo, and what the comparison found, also when it failed. It holds no photos. It is
kept until the app is closed.

## Checks

- `LensSetup530Test` (19) and `LensSetupRunner530Test` (4): whole setups on two made-up phones, in daylight and under a lamp, with lenses that fail, are too near, or never settle, and with photos that come late or not at all.
- `LensSetupSettings530Test` (3): the owner's settings return after every way a setup can end, and the matches stay with the phone.
- `LensPicture530Test` (4), `LensSetupSaver530Test` (1), `LensSetupRig530Test` (2): the photo that is compared, whose photo it is, and the camera's side of a setup.
- `LensSetupScreen530Test` (10), `LensesDialog530Test` (7): every screen, its words and its buttons.
- 2,221 unit tests in one process, as CI runs them.
- Reference pictures: 67 M9 and Monochrom, 76 M10-R, none changed.
- 129 faults planted one at a time in the new code, each of which made a test fail.

## Limits

- **Not tried on a phone.** The phones, lenses and photos in the tests are made up, and the machine they run on has no OpenCV: laying the photos over each other is replaced there.
- The table above comes from two cameras, one of which was cropped to stand in for a telephoto. No pair of a phone's real lenses has been matched this way.
- One setup covers one kind of light. For both, it has to be done in daylight and under a lamp.
- The front camera is listed but not matched: it cannot photograph the same thing without the phone being turned.
- "Enough colours" is a rough count from the viewfinder. The comparison decides.
