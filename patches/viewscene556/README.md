# VIEWSCENE556 and LENSROW556: the viewfinder shows the lens's correction, and the lens buttons are always there (5.56)

## 1. The viewfinder shows what the last photo was corrected by

Since 5.55 a matched lens's photo is set by the main camera's photo of the same place. Only the photo had it: the viewfinder went on showing the lens a little too red or too green.

Once a photo of a lens was compared, the viewfinder of that lens is now drawn with the same answer:

- It comes in over one second, and a later photo that says something else goes on from there.
- It stays for as long as the lens keeps the light the main camera read, and goes as gently as that light when it is let go. It is gone once the main camera reads the light anew.
- A white that was measured by tapping has no such answer, and neither has a frame lit by a flash. Presets and Kelvin values have it, as in the photo.
- It applies to M9, M9+ and M10-R. Monochrom photos are not corrected either.
- Only the drawn picture changes. Everything that measures in the viewfinder's picture (the automatic white, the comparison at a lens change, the M10-R's meter) reads it as before.

The shaders are the same. The answer goes into the matrix that takes the phone's own colours out of the picture.

### A pause no longer loses the answer

When the viewfinder was away for more than two seconds (a long exposure, or a quick look elsewhere), a lens starts anew with the light that was kept, but 5.55 forgot what its photo had said. The answer is now carried over, for the viewfinder and for the next photos, if it is the same lens and still the same reading by the main camera. It also arrives when the comparison is finished only after the pause.

### Why the photo's answer fits the viewfinder

What is corrected is the tint in the phone's shading map, and the viewfinder's map is another one than the photo's. In 18 photos of one phone (Xiaomi 15 Ultra) the averages of the two maps are mostly within half a percent of each other, and up to 1.2 % apart on the main camera. For the ultra-wide they are 1.1 to 3.3 % apart in red, but its photo map is off by about as much in the middle of the frame, so that number cannot be trusted. The record now holds the difference (`averageFromPhoto`, below `evenColour538`), to decide later whether it has to be counted.

### What it does not do

- It shows only after the lens's first photo that could be compared. Before that, the viewfinder is as it was.
- The tint that changes towards the corners stays in the viewfinder. Photos have most of it taken out (5.38).
- What is blown out in the viewfinder can get a tint of up to the size of the step (mostly below 3 %). The photo keeps it white.

`sameScene556` in the viewfinder's record holds the step that was drawn.

## 2. The focal length buttons were sometimes missing

After some starts, the row with the focal lengths and the lock button beside it did not appear until the camera was started again, for example by changing to Motion and back.

The buttons are filled in with the next picture of the screen. If the camera was ready before that, the last check found no buttons and hid the row. The only thing that would have shown it again was a change of its layout, and a hidden row is never laid out.

The row is now told whenever its buttons have been set. Nothing in this depends on the phone.

## Tests

The whole suite in one process: 2,816 tests. New are `LensRow556Test` (3; two of them fail without the change), `M10RViewScene556Test` (1) and eight in `LensSameScene555Test`; `LensShadeView539Test` also checks the new record. 39 faults planted one at a time in the changed files are all caught.

The fixed reference pictures have no matched lens in them and stay as they are.
