# M10-R detail working buffers

The 4.07 M10-R detail stage measures noise using the original RGBA rows. When the measured noise calls for filtering, it takes the immutable RGB snapshot before any worker starts writing. Luma-only filtering needs nine temporary planes per worker. Chroma filtering uses thirteen. The filters overwrite each active plane before its first read.

The build runs the same deterministic input through 4.06 and 4.07 at three gain settings and all four luma/chroma filter selections. It compares pixel bytes, row padding, noise estimates and edge statistics on the host and on emulated ARM64. The installer check compares the machine code in each packaged Android ABI with its fresh native build and the accepted 4.06 baseline.

The existing 50 MP JPEG overlap benchmark reports the detail stage in each measured shot under `rendererStages.detail3D`. Both benchmark arms on 4.07 use this detail implementation. Cross-version latency comparisons require matching inputs and settings.
