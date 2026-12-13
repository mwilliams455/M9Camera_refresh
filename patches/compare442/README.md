# M9Cam 4.42 · Gallery comparison

Adapt [PhotonCamera eefa99a](https://github.com/eszdman/PhotonCamera/commit/eefa99a40865d72d0f44acc7a9e969ac719f3d38)
to the comparison viewer on 4.41. A fitted photo reads 100% in Compare.
The single-photo viewer keeps its existing pixel-based percentage.

Each pane tracks the zoom factor and the change in the centre as fractions
of the upright image. The two starting positions are captured together
when a pane takes control, so rapid updates accumulate even before the
other view draws. A target may reach its own scale or pan limit. Reversing
the gesture restores the original alignment as soon as bounds permit it.

## Check on a phone

1. Compare a photo with a lower-resolution copy. Pinch and pan from either
   pane. The same detail should stay in view on both sides.
2. Turn Sync off. Line up different crops, then turn Sync on. Neither photo
   should jump. Pinch again to move both relative to that alignment.
3. Try a portrait JPEG with EXIF rotation alongside an upright copy. Switch
   pages or rotate the display, then repeat from the other pane.
4. Leave Compare and check single-photo zoom. The camera, rendering,
   capture settings and saved file formats are unchanged.
