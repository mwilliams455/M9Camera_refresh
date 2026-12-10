# M9 white balance presets

Tap WB on the M9 shooting rail to select Auto, Tungsten, Fluorescent 1, Fluorescent 2, Sunlight, Flash, Cloudy, Shade, a centre-spot measurement, or colour temperature. Long-press WB to return to Auto. Measurement uses the existing linear RAW spot sampler. The Kelvin picker follows the M9 steps of 100 K from 2000 to 5000 K, 200 K to 8000 K and 300 K to 13100 K.

Named whites are derived from the Leica M9 channel gains published in [darktable's white balance data](https://github.com/darktable-org/darktable/blob/master/data/wb_presets.json). Fluorescent 1 uses the fluorescent measurement and Fluorescent 2 the daylight-fluorescent measurement. The M9 target colour matrices convert those gains into portable scene chromaticities. Each phone lens uses its own physical colour and calibration matrices to express that white in sensor coordinates. These measured references approximate the camera presets.

The controlled live view undoes the gains actually reported by the ISP and applies the selected physical white through the same colour transform as the JPEG. On the processed preview fallback, a residual correction accounts for any difference between the reported gains and the requested gains. The normal M9 shutter freezes its selection at capture admission. Queued JPEG and DNG jobs share that selection. DNG stores the physical sensor neutral in AsShotNeutral, where RAW editors can use or change it.

The regression suite covers all seven named lights, the full Kelvin range, measurements, both reference-illuminant orders, the Xiaomi 15 Ultra calibration, the preview fallback and a settings change between capture and save.
