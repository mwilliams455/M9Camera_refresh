# M9Cam 3.76 M10-R RAW saving

M10-R Colour now exports the physical camera matrices and white balance chosen for each exposure in DNG-only and DNG + JPEG. In 3.75 the renderer returned a DNG profile only after applying an optional RAW-stream calibration. The save job required that profile even when the renderer had already validated the ordinary Camera2 matrices and selected the handset’s automatic white balance or the manual gains in the shutter request.

The writer checks the RAW16 buffer, image timestamp and Camera2 frame identity before writing. JPEG processing loads its native library when JPEG work starts. A failed write and a failed gallery announcement have independent outcomes. A thumbnail callback cannot invalidate a JPEG that MediaStore has already published.

The regression suite exercises automatic and manual white balance, matched and mismatched frames, paired and RAW-only saves, output creation failure, and exceptions after publication. Run `python3 scripts/ci/prepare_376.py DEST` to reconstruct the app.
