# M9Cam 3.59 AUTOISORULE — the M9 Auto ISO rule for colour and Monochrom

Parent: **3.58-monotiming** (27358). Candidate: **3.59-autoisorule** (27359). Test build. Only
the ISO/shutter split changes; the metered brightness and its timing are those of 3.58. No native
library changes.

## Why

3.56–3.58 made the exposure level steady, but the readout still swapped ISO for shutter speed at
the same brightness. In the 3.58 Monochrom recording (Motion mode), the plan moved between
1/665 s at ISO 3200 and 1/110 s at ISO 529, which are the same exposure.

Cause: both profiles first split the exposure on a shutter-priority curve whose ceiling is
multiplied by a "dynamic factor". That factor comes from the gyro's shake estimate and from the
digital zoom (`getDynamicScalingFactor`, 0.2×–2.5×). The allocator then kept the curve's shutter
time as its preferred time. So the split followed hand shake and zoom, not the scene:
- **Colour:** `IsoExpoSelector.finishM9Allocation2G` passed the curve's shutter time to
  `M9ExposureAllocation.allocate` as `preferredTime`.
- **Monochrom:** `preserveMonoRawEnergy1A` passed it to `MonoRawExposure1A.allocateAutomatic`.

## Rule (Leica M9 firmware 1.216, BODY controller, A mode)

From the firmware research on the M9 body controller used for 3.56 (Auto ISO, A mode):
1. Start at the lowest ISO and compute the shutter time for the metered exposure.
2. While that time is slower than **Slowest speed**, step to the next permitted ISO, up to the Auto
   ISO maximum.
3. At the maximum, the shutter time may run slower than Slowest speed, so the exposure is kept.

The M9 Monochrom shares the body controller, so the same rule applies to both profiles.

## Change

1. **`M9AutoIsoRule1A`** (new, pure): the rule above.
   - Permitted ISOs: nominal third stops (… 160, 200, 250, 320 …) between the sensor's minimum
     and the Auto ISO maximum, with both limits included.
   - Shutter time: continuous between the steps, so it sits between Slowest speed and a third
     of a stop faster.
   - At the Auto ISO maximum, the time can run up to the existing automatic limit (Photo's
     shutter limit, otherwise the sensor's).
2. **Where it applies:**
   - Hand-held automatic Photo and Motion, in both profiles.
   - Motion behaves as if Slowest speed were **1/125 s**, the fastest M9 menu value, so it keeps
     its fast shutter.
   - Tripod, manual ISO or shutter, and other modes are unchanged.
3. **Colour:** `finishM9Allocation2G` re-splits the same target with the rule.
   - The plan carries the limits it used (`M9ExposurePlan1A.getAutoIsoRule359`).
   - Diagnostics: `autoIsoRule359` in the allocation snapshot; the reason is prefixed
     `m9_auto_iso_rule:`.
4. **Monochrom:** `planMonoExposure1A` re-splits the same target as `preserveMonoRawEnergy1A`
   with the rule.
   - Flag: `FLAG_M9_AUTO_ISO_RULE` (`m9AutoIsoRule359` in diagnostics).
   - The ISO-ceiling, slowest-speed and tap "LIMITED" flags follow the new split.
5. **M9 meter timing:** both rescalers (3.56 colour, 3.58 Monochrom) re-split a timed exposure
   change with the same limits, instead of "shutter first, then ISO".
6. **Switch:** "M9 Auto ISO rule" (`pref_m9_auto_iso_rule`, default on), shared by both menus.
   - Off: exactly the 3.58 behaviour.
   - Without a settings context (unit tests that mock `PhotonCamera`), the rule is off, so the
     existing planner suites keep testing the 3.58 path.

The live preview still runs on the phone's own exposure with GL scaling, so a longer plan
shutter does not slow the viewfinder.

## Tests

- `M9AutoIsoRuleTest` (12, pure JVM):
  - the 3.58 pair swap maps to one pair (ISO 640, 1/133 s in Motion);
  - lowest ISO first;
  - an ISO walk over 13 EV: ISO never drops as the scene darkens, the shutter is at or faster
    than Slowest speed below the maximum, the ISO below would have been too slow, and the
    exposure is kept;
  - third-stop steps keep the shutter just under Slowest speed;
  - at the ISO maximum the shutter runs slower;
  - minimum and maximum boundaries;
  - Motion 1/125 s;
  - modes and manual control;
  - permitted ISO list;
  - bounds validation;
  - re-split after a meter-timing change;
  - off without settings; diagnostics.
- javac on every changed file: no errors (3.58: none either).
