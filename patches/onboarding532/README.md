# ONBOARDING532: the first steps in the app (5.32)

Whoever opens M9Cam for the first time picks a camera from three photos, gets three short tips on the real camera screen, and is offered the lens setup of 5.30 once. The app asks for the camera at the start and for
nothing else. **Settings → How to use M9Cam** has it all to read again.

## Why

The first start asked for five things in a row, camera, microphone, photos, videos and a folder, before anything of the app was to be seen, and closed after a no. Nothing told a new owner that the name on the screen changes
the camera, or that holding a control sets it back to automatic.

## What a new owner sees

1. **Pick a camera.** The same photo as the M9, the Monochrom and the M10-R develop it, on a page that scrolls. The page is made from the list of cameras (`CameraPorts`), so a fourth will get its card there.
2. Android's question for the camera.
3. **Two tips** on the live camera: the lenses and the camera's name, then brightness, white balance and focus. What a tip talks about is framed. **Skip** ends all of it.
4. **After the first photo**, a third tip: where the photo is. It waits until the photo is on its button and nothing is being taken.
5. **Make your lenses match?** only with a second lens on the back that is not measured. **Set up** starts the lens setup, **Not now** ends the tour. It is not asked again.

An app that already has settings is not new: owners of an earlier version see none of it, and their settings and permissions stay as they are. Another app that wants a photo, and the lock screen, get the camera right away; the tour
then waits for the first start by its owner.

## Permissions

| What | Asked for | After a no |
|---|---|---|
| Camera | at the start | says why, and leads to Android's settings when Android no longer asks |
| Storage (Android 10 and older) | at the start, with a reason | the same |
| Microphone | when a video mode is opened | video without sound, and a line that says so |
| DCIM folder | when a video mode is opened, with the switch for JSON files, and for saving or restoring settings | stays in the mode it was in; the JSON switch goes back off |
| Photos and videos of other apps | once, in the gallery | the gallery shows M9Cam's own photos |

Photos were never saved through the DCIM folder, only the files next to them. If Android takes the folder back, as it does with apps that are not used for months, a video mode gives way to photo mode at the next start; before, the app asked for the folder before showing anything.

## The help page

The marks of the camera screen with what they do: lenses, cameras, brightness, automatic, focus, photos and size. **Show me** brings the three tips back on the camera screen. **Compare cameras** opens the page with the three photos;
the back key leaves the camera as it is.

## The photos

`onboarding532_m9.jpg`, `_m10r.jpg` and `_monochrom.jpg` are one photograph of a coffee cup by Rachel Michetti for Pikolo Espresso Bar, given to the public domain (CC0), as it comes with scikit-image. It was turned into the RAW file of a
lens without any error, in daylight, and each of the three was then developed from that file by the app's own code for that camera, in its standard settings (the M10-R on Daylight). So they show what the
cameras do with one and the same scene, but not a photo taken with the phone.

## Corrected on the way

When a screen is built anew right after another action, `lockUIForBurst` could reach for buttons that were gone, and the app would have closed. With permissions now asked for in the middle of using the app this could have happened more often.
The actions now hold on to the buttons they were meant for.

## Checks

- `FirstStart532Test` (17): the whole first start on the real camera screen, on Android 9 and 15: the pick, Android's questions with a yes, a no and no answer, video modes, another app's photo and the lock screen.
- `Tips532Test` (17): each tip, what it frames, when the third one may come, large text on a small screen, and what the help page asks for.
- `Onboarding532Test` (11), `SettingsHelp532Test` (8), `LibraryQuestion532Test` (5): who is new, what needs which permission, the help page in all three menus, the folder question and the gallery's.
- `LensSetup530Test` (20): the menus' new order.
- 2,288 unit tests in one process, as CI runs them.
- Reference pictures: 67 M9 and Monochrom, 76 M10-R, none changed.
- 117 faults planted one at a time in the new code, each of which made a test fail.

## Limits

- **Not tried on a phone.** The camera screen in the tests is the real one, but the camera behind it is not, and Android's own questions are answered by the tests.
- The texts are in English only.
- The tips cannot be seen by owners of an earlier version unless they open them on the help page.
