# 4.63 M10-R Auto profile cycle rescue

The patch applies to the verified 4.62 source. It changes the final photographic white before the renderer and the paired DNG bind it. The live viewer, successful primary selections, manual white balance and other camera modes keep their existing paths.

- Require a frame-bound, integrated Auto decision with a vendor fallback and matching PROFILE_CYCLE values in the primary trial and the fallback reason.
- Reuse the current frame's Camera2 Option C trial. A first-pass solution or an accepted recovery from the existing guarded retry may qualify. The original retry rules, sample densities and same-frame checks remain in force.
- Check the source timestamp and frame number, reproduce the target gains, check the lamp locus, and run the existing 4.52 refinement against the original RAW grid and physical shading map. Require an applied refinement and a plausible final white. Any veto retains the original decision.
- A rescue writes m10rPhotoWhiteBalance.route449 = M10R_AUTO_OPTION_C463. Inspect previousDecision463, neutralCheck452, physicalAsShotNeutral and m10rCycleRescue463.applied. The original solverStatus remains PROFILE_CYCLE for traceability. Successful rescues report FIRST_PASS or RECOVERED in m10rCycleRescue463.path. m10rOptionC462 continues to log the selector trial before refinement.
- No new device tuning or spatial mixed-light correction is part of this patch. The existing sensor translation is still an approximation.

Run scripts/ci/prepare_463.py with the standard CI inputs. Source pins cover the build metadata and all Java changes. The verifier adds 12 rescue tests and the package check requires the new DEX markers. Test on a phone with M10-R Auto and RAW + JPEG. Compare the DNG neutral against the final physicalAsShotNeutral and verify that other fallback reasons do not change.
