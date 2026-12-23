# M9Cam 4.88 · Change renderer while photos are saving, and a faster M9 noise step

Based on 4.87. Version code 27501. No new switches, no change to any look, exposure or white balance.
Every finished pixel is the same as in 4.87.

## Nothing waits for a save any more (`SWITCHSAVE488`)

Until 4.87 the renderer, ISO, shutter, EV, focus, white balance, resolution, mode and settings controls all
stayed locked until every file of every photo was saved. After a 50 MP M10-R photo that was about 6 seconds,
most of it after the shot was already in the gallery button.

Now they are locked only while the photo is being taken: from the shutter until its RAW is with the save queue
(`CaptureController.isStillCaptureActive`), about 1 second at 50 MP. Self-timer, burst, bracketing and video lock
them as before. A bracket still starts only when nothing is saving.

That RAW hand-over is the point that matters. Changing the renderer closes the camera, which cancels a shot that
has not been handed over. After it, the photo has its own copy of everything: M10-R and Monochrom read the
settings frozen at the shutter (`ProfileCapture`), and M9 takes its own when it joins the queue.

What had to change so that this is safe:

- **One render at a time.** M9 and M10-R share a queue, Monochrom has its own, so after a switch both could
  render at once, at about 1 GB each for 50 MP. The queues now take turns in the order they ask
  (`capture/RenderTurn488`). The DNG writer takes no turns, because an M10-R render waits for it.
- **One count of photos in memory.** Whether another shot fits (`RawCaptureBudget`) now counts both queues.
- **The finished photo goes to the screen showing now.** A renderer change builds a new camera screen. The
  gallery button already carried over; an open quick preview is now updated too.
- **A settings change that restarts the app waits for the photos.** Leaving Settings after such a change, a
  settings reset and a backup restore end the app's process. They now say so and wait until nothing is being
  taken or saved.

## M9 noise step (`NOISEVECTOR488`)

The user's 50 MP M9 photo with 4.87 spent 1.7 s in the quiet-colour noise step, against 1.1 s in the 4.85 one.
The code was not slower: on that photo's RAW, 4.86's version is 15% faster than 4.85's. The step took longer the
more noise it found, because each pixel went down one of many branches.

It now works on runs of 256 pixels, one operation at a time with no branches, so the compiler does several
pixels at once. The arithmetic and its order are the scalar reference's.

On the user's photo (50 MP, 4-core x86 host, medians of five runs):

| Noise profile | 4.85 | 4.87 | 4.88 |
|---|---|---|---|
| Typical for the shot | 1,459 ms | 1,210 ms | 474 ms |
| A quarter of it | 1,027 ms | 922 ms | 459 ms |

Same samples, counts and statistics every time.

## Checked

- `RenderTurn488Test`: renders in different queues never overlap, a failed render gives up its turn, both
  renderer queues take turns and the DNG writer does not.
- `RendererSwitchLifecycleTest`: on the real camera screen, controls are open during a save and closed until the
  RAW is handed over; after M9 to M10-R the photo finishes and the same gallery button gets it.
- `RestartWait488Test`, `QuickPreview487Test`, `QuickPreviewScreen487Test`, `M9OverlayPolicyTest`.
- `patches/fasterfullres486/host/exact486.cpp`: the noise step against the frozen scalar reference, also under
  AddressSanitizer and UndefinedBehaviorSanitizer, and on arm64 (qemu). CI runs it on x86 and arm64.
- The 3.47 memory-pressure and 3.49 scheduling, statistics and ThreadSanitizer checks.
- The M9 and M10-R golden renders keep every pin.

**Not measured on the phone yet.** Expected at 50 MP for M9: about 1 s less.
