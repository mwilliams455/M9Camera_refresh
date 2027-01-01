# NOBRANDS549: what a phone calls itself no longer decides how it is treated (5.49)

PhotonCamera, which M9Cam is built on, treats phones differently by the brand that they report. 5.48 showed what that can do: a phone that reports another maker's name could not open its front camera. This version goes through all the other places.

## What changed

- **One way of receiving RAW pictures** (`RawReader549`). PhotonCamera asked Android for a special kind of memory, except on phones of seven brands. Android's documentation does not mention it for RAW pictures, and the plain kind is what every phone has to support. At the usual size every phone now gets the plain kind. The full resolution (50 MP) keeps the special one on every phone, as before.
- **No map of another phone.** On phones of one brand, a flat map of the lens's brightness was taken for a fake and replaced by a fixed one, measured on a phone of a different brand. A flat map now stays flat, as on all other phones.
- **A list of lenses only counts on the phone that it is for.** PhotonCamera has files for some phones, found by the name that the phone reports; 19 of the 22 that come with the app list the lenses to use. If one of those lenses does not exist, the file is for another phone, and the app looks for the lenses itself. Before, it kept whatever happened to exist.
- **Lenses from such a file are tried the other way too**, if Android never opens them under the name in the file (5.48 left them alone). A name that opened once is never changed.
- A special case for a brand in the part of the camera code that M9Cam does not use is gone.

## What still looks at the name

- **Which way a lens is asked for first**, if Android hides it: through camera 0, or on its own. Phones differ in this, and nothing but trying tells them apart. If the first way fails, the other one follows (5.48). Lenses that Android lists are not affected, whichever way is used.
- **Which file is looked up**, see above. Besides the list of lenses, these files hold noise figures for RAW files of phones that give none. They do not change the colours in any of the three modes.
- The name is written into photos, RAW files and diagnostics.

`RawReader549Test` goes through the whole source and fails if anything else starts to depend on the name. Settings that only one maker's phones know (for the full resolution) were already used only if the phone says that it knows them.

## Checks

- The whole suite in one process, as on GitHub: 2,670 tests, no failures. Seven tests are new: `RawReader549Test` (3), three in `CameraRoute548Test` and one in `LensShadeUses538Test`.
- `CameraRoute548Test` changed in one place: it expected a name from a phone's file to be kept even if it never opens.
- `LensMatchFeedback526Test` failed once on a busy computer. It waited for the comparison of two photos before the tap that starts it had arrived, so it did not wait at all. It now waits after the tap; with a comparison that is slowed down on purpose the old test fails and the new one passes. The app is unchanged there.
- 18 planted faults, all found. One was missed at first: that no name is put right any more as soon as one lens has opened.
- Reference pictures: the 72 of M9 and Monochrom mode and the 80 of M10-R mode are unchanged.

## Limits

- **Not tried on a phone.** On a phone that reports one of the seven brands nothing changes at the usual size. On the others the kind of memory is new for M9Cam.
- No phone that hides its lenses from Android's list was available, so the order of the two ways stays as PhotonCamera had it.
