# M9Cam 3.77 M10-R subject tracking

The M10-R sharp preview now supplies frames to the host's existing people, cat and dog tracking controllers. The automatic bracket and tap-selected targets use the active camera's continuous picture autofocus and the shared Capture settings.

Each preview session supplies its configured lens and first sensor timestamp. The renderer publishes the displayed viewport, rotation, mirror state and frame time. Manual focus, magnification and a frozen lens transition release the geometry. A redraw keeps the original frame time.

Run `python3 scripts/ci/prepare_377.py DEST` to reconstruct the app. `M10RTrackingPreviewTest` exercises the M10-R draw and the existing controllers with deterministic detector outputs. It checks no-tap brackets and AF submissions, tap tracking inside the sharp image, session replacement, stale frames and manual focus.
