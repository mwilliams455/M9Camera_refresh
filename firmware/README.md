# Leica firmware: hashes only

No Leica firmware is kept in this repository: not the original update files, not decrypted
images and not anything extracted from them. Research that needs a firmware image downloads
the public original and decrypts it at run time, then checks every file against the hashes
below.

| File | SHA-256 |
| --- | --- |
| `m9-1_216.upd` (M9 1.216, original) | `c3d30d7124abe6a3674cf2095719c178454b8773b1454cb70cf54ae468024da4` |
| `Mm-1_022.upm` (M Monochrom 1.022, original) | `53330385edfbfb9beeffa06645bffa2789e27dda614869107698919464f80ad8` |
| `m9-1_216.decrypted.upd` (M9 1.216, decrypted) | `4f962bb7799ad9a6745ab36c2a3ba59757bfcbd205f50472ddf1b904a5756d20` |

Both originals are mirrored by Red Dot Forum:

- `https://reddotforum.com/Firmware_files/M9%2C%20M9-P%2C%20M-E/m9-1_216.upd`
- `https://reddotforum.com/Firmware_files/M%20Monochrom/Mm-1_022.upm`

## Reproduce the decrypted M9 image

The two updates share an encrypted body, which yields the XOR key
(the archived `.github/workflow-archive/m9-sharpness-gateb-forensics.yml` does the same):

```sh
python3 tools/recover_m9_key_from_shared_body.py m9-1_216.upd Mm-1_022.upm \
  --m9-out m9-1_216.decrypted.upd --meta-out recovery_meta.json
sha256sum m9-1_216.decrypted.upd   # must print 4f962bb7...
```

Run it outside the checkout. `.gitignore` refuses firmware files so they are not committed again.
