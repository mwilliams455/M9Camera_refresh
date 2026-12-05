# M9Cam 3.88: save dark photographs whose RAW sits mostly on the black level

With 3.87 the 50 MP RAW renders, but a dark M9 photograph (ISO 2000, a dim room) still saved
only the DNG, with no JPEG and no Leica profile:

    org.json.JSONException: Forbidden numeric value: NaN
        at M9R35Renderer.toneForensics1A(M9R35Renderer.java:5875)
        at M9R35Renderer.renderNativeProspectiveCore(M9R35Renderer.java:4700)
        at M9R35Renderer.renderNativeSourceProduction1P(M9R35Renderer.java:2210)

The remosaiced 50 MP readout of a dark room puts more than half of its samples exactly on the
black level, so the RAW median is 0. The M9 tone notes (`toneForensics1A`, diagnostic only: they
never change a pixel) write the span from the median to the brightest samples in stops, which has
no value over 0. Android's JSON refuses NaN, and the exception ended the render 6.9 seconds in.
A 12.5 MP frame that dark fails the same way; the binned readout rarely gets there.

## Changes

- **M9 tone notes** write every number through `putFinite1A`: a value with no meaning (NaN or
  infinite) is written as `null`; every finite value is written exactly as before.
- **Golden render** (`scripts/ci/golden`): M9 colour and Monochrom render a dark room whose RAW
  median sits on the black level. 3.87 fails this check in the M9 core, as the phone did.

## Unchanged

- Pixels: the tone notes are read-only. The golden render's pinned hashes are unchanged.
- Speed and memory.
- Monochrom: it has no tone notes and already rendered the dark room at 12.5 and 50 MP.

## Verification

Run `python3 scripts/ci/prepare_388.py DEST` to reconstruct the app.

- `M9DarkFrameToneNotesTest`: the RAW tail of a frame with six in ten samples on black has a
  median of 0; the tone notes are still written, with the three spans over the median as null and
  the RAW quantiles as numbers; notes without a meter median are written; an ordinary frame keeps
  its exact numbers.
- Golden render: the dark room through both production cores.
- On the host, the dark room at 4096 x 3072 and 8192 x 6144 fails 3.87's M9 core with the
  phone's exception at the same line, and renders with 3.88; Monochrom renders it in both.

## Still needs a device

- A dark 50 MP M9 photograph: JPEG, DNG and Leica profile saved.
