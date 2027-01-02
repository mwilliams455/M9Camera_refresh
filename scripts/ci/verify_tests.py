"""Build the app and verify the selected Android regression suites from JUnit XML."""
import argparse
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

SUITES = {
    "MonoReadinessDialogTest": 4,
    "MonoExposureReadinessTest": 27,
    "MonoReadinessExportTest": 3,
    "MonoPrimaryEvidenceTest": 7,
    "MonoDiagnosticPreferenceTest": 5,
    "StillCaptureLifecycleTest": 44,
    "MonoPlanObservationTest": 32,
    "ProfileCaptureTest": 6,
    "FocusTrackingAfTest": 7,
    "FocusTrackingLifecycleTest": 3,
    "FocusPointLayoutTest": 4,
    "TouchFocusTest": 20,
    "TouchFocusHandoverTest": 36,
    "GalleryThumbnailThreadTest": 7,
    "RendererSwitchLifecycleTest": 5,
    "ExifHistogramRequestTest": 6,
    "RawSizeCompatibilityTest": 29,
    "GalleryPauseLifecycleTest": 5,
    "CaptureControllerTest": 3,
    "RawGeometryTest": 22,
    "ColorCorrectionTransformTest": 5,
    "CustomColorGuardTest": 28,
    "NoiseGuardTest": 22,
    "NoiseBoundaryTest": 9,
}
PHONE_CASE = "phoneReportMissingAeModeAndStateUsesMeasuredExposureAndAppliesEvOnce"
# Robolectric discovery can emit empty XML reports for unselected suites, and which ones varies
# between runs (AfContinuityTest, IszSettleCounterTest and M9LinearManualLifecycleTest were seen
# first; M9LinearRulerSelectionTest and UltraHdrHeicGalleryUtilTest appeared on main's 4.31 run).
# An unselected report is accepted only when it holds no tests at all; one that ran a test fails.


def short_name(suite):
    return suite.get("name", "").rsplit(".", 1)[-1]


def verify(directory):
    suites = [ET.parse(p).getroot() for p in sorted(directory.glob("TEST-*.xml"))]
    for suite in suites:
        if any(int(suite.attrib[k]) != 0 for k in ["failures", "errors", "skipped"]):
            raise ValueError(f"Failing or skipped tests in {suite.get('name')}")
        if any(c.find(k) is not None for c in suite.findall("testcase")
               for k in ["failure", "error", "skipped"]):
            raise ValueError(f"Failing or skipped testcase in {suite.get('name')}")
    unselected = [s for s in suites if short_name(s) not in SUITES]
    ran = sorted(s.get("name") for s in unselected if int(s.attrib["tests"]) != 0 or s.findall("testcase"))
    if ran:
        raise ValueError(f"Unselected suites ran tests: {ran}")
    empty_reports = sorted({s.get("name") for s in unselected})
    suites = [s for s in suites if short_name(s) in SUITES]
    by_name = {short_name(s): s for s in suites}
    if set(by_name) != set(SUITES) or len(suites) != len(SUITES):
        raise ValueError(f"Expected all {len(SUITES)} suites exactly once; found {sorted(by_name)}")
    counts = {}
    for name, expected in SUITES.items():
        suite = by_name[name]
        cases = suite.findall("testcase")
        count = int(suite.attrib["tests"])
        if count != len(cases) or count != expected:
            raise ValueError(f"Unexpected test count in {name}: {count}")
        counts[name] = count
    if not any(c.get("name") == PHONE_CASE for s in suites for c in s.findall("testcase")):
        raise ValueError("Missing regression for the user's mono AE metadata report")
    return {"status": "PASS", "tests": sum(counts.values()), "failures": 0,
            "errors": 0, "skipped": 0, "suites": counts, "emptyUnselectedReports": empty_reports}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    retry_test = "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/AutomaticSubjectAfRetryTest.java"
    if (args.source / retry_test).is_file():
        SUITES["AutomaticSubjectAfRetryTest"] = 1
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/views/MultiFaceOverlayTest.java").is_file():
        head_pairs = args.source / "app/src/main/java/com/particlesdevs/photoncamera/control/subject/SceneHeads.java"
        SUITES["MultiFaceOverlayTest"] = 4 if head_pairs.is_file() else 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/SceneHeadDisplayTest.java").is_file():
        SUITES["SceneHeadDisplayTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/SceneHeadOutputNamesTest.java").is_file():
        SUITES["SceneHeadOutputNamesTest"] = 1
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/HeadFrameTimingTest.java").is_file():
        controller = args.source / "app/src/main/java/com/particlesdevs/photoncamera/ui/camera/HumanSubjectFocusController.java"
        SUITES["HeadFrameTimingTest"] = 11 if "startPrimaryMotion(" in controller.read_text() else 5
        if "uprightSelection" in controller.read_text():
            SUITES["HeadFrameTimingTest"] = 16
        if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/RepeatedFaceSupportTest.java").is_file():
            SUITES["RepeatedFaceSupportTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/LowerBodyAcquisitionTest.java").is_file():
        SUITES["LowerBodyAcquisitionTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/ObjectWorkTest.java").is_file():
        SUITES["ObjectWorkTest"] = 5
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/PetLabelTest.java").is_file():
        SUITES["PetLabelTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/PetSpeciesEvidenceTest.java").is_file():
        SUITES["PetSpeciesEvidenceTest"] = 4
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/control/subject/DogFaceCorrectionTest.java").is_file():
        SUITES["DogFaceCorrectionTest"] = 5
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/util/TrackingTraceExportTest.java").is_file():
        SUITES["TrackingTraceExportTest"] = 4
        SUITES["TrackingTraceSettingsTest"] = 2
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9ShadingParallel1ATest.java").is_file():
        SUITES["M9ShadingParallel1ATest"] = 4
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/M9DngProfileStagingTest.java").is_file():
        SUITES["M9DngProfileStagingTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/M10RDngLookTest.java").is_file():
        SUITES.update(M10RDngLookTest=3, M10RRawSaveTest=8)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/renderprofile/M10RDiagnosticPreferenceTest.java").is_file():
        SUITES.update(M10RDiagnosticPreferenceTest=1, M10RRawSaveTest=10)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RDngHandoffTest.java").is_file():
        SUITES["M10RDngHandoffTest"] = 4
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M10RBenchmarkRunnerTest.java").is_file():
        SUITES.update(M10RDngHandoffTest=6, M10RBenchmarkRunnerTest=6,
                      M10RSaveBenchmarkTest=3, M10RBenchmarkPixelsTest=3)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M10RBenchmarkResourcesTest.java").is_file():
        SUITES.update(M10RBenchmarkResourcesTest=3, M10RBenchmarkRunnerTest=9)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M10RBenchmarkThreadCpuTest.java").is_file():
        SUITES.update(
            M10RBenchmarkPreviewTest=6,
            M10RBenchmarkRunnerTest=16,
            M10RBenchmarkThreadCpuTest=3,
        )
    if (args.source / "app/src/main/java/com/particlesdevs/photoncamera/control/tracking/TapSelectRetry.java").is_file():
        SUITES["FocusTrackingLifecycleTest"] = 4
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/CameraStartupTest.java").is_file():
        SUITES["CameraStartupTest"] = 7
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/StillRawResolutionTest.java").is_file():
        SUITES["StillRawResolutionTest"] = 12
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/CameraReturnTest.java").is_file():
        SUITES["CameraReturnTest"] = 9
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/CameraStartReportTest.java").is_file():
        SUITES["CameraStartReportTest"] = 6
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/RawReadoutOriginTest.java").is_file():
        SUITES["RawReadoutOriginTest"] = 8
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/gallery/helper/DngTagsTest.java").is_file():
        SUITES["DngTagsTest"] = 6
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/gallery/helper/ExifNumbersTest.java").is_file():
        SUITES["ExifNumbersTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RUnbinnedMappingTest.java").is_file():
        SUITES["M10RUnbinnedMappingTest"] = 2
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9DarkFrameToneNotesTest.java").is_file():
        SUITES["M9DarkFrameToneNotesTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/DngGainMapAreaTest.java").is_file():
        SUITES["DngGainMapAreaTest"] = 4
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/RawSensitivityPushTest.java").is_file():
        SUITES["RawSensitivityPushTest"] = 6
    budget_suite = args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/RawCaptureBudgetTest.java"
    if budget_suite.is_file():
        # 4.79 adds the free-memory admission cases.
        SUITES["RawCaptureBudgetTest"] = 8 if "minimumIsAdmittedWithoutMemory" in budget_suite.read_text() else 4
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPreviewControlsTest.java").is_file():
        SUITES.update(M10RPreviewControlsTest=2, MonoExposureReadinessTest=31)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RLateMetadataDisplayTest.java").is_file():
        SUITES["M10RLateMetadataDisplayTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9RawHashDiagnosticTest.java").is_file():
        SUITES["M9RawHashDiagnosticTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/M9DngProfileParallelLookTest.java").is_file():
        SUITES["M9DngProfileParallelLookTest"] = 3
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/M9SaveReasonTest.java").is_file():
        SUITES["M9SaveReasonTest"] = 6
    meter_suite = args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9TrackedSubjectMeterTest.java"
    if meter_suite.is_file():
        SUITES["M9TrackedSubjectMeterTest"] = 9 if "twoIndependentBrightFaceFramesProtectHighlightsOnce" in meter_suite.read_text() else 5
    if (args.source / "app/src/main/java/com/particlesdevs/photoncamera/m9/render/M9DngPublication.java").is_file():
        SUITES.update(M9LensFalloffTest=3, M9TungstenGuardTest=3, M9ShootingProfilesTest=17, M9BracketTest=13)
    render_tests = args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render"
    if (render_tests / "M9EdgePlacementGateScanTest.java").is_file():
        SUITES.update(M9EdgePlacementGateScanTest=2, M9LensFalloffBandsTest=2)
    if (render_tests / "M9Jpeg347Test.java").is_file():
        SUITES["M9Jpeg347Test"] = 6
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9JpegSignatureReaderTest.java").is_file():
        SUITES["M9JpegSignatureReaderTest"] = 4
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9PlacementSteadyGateTest.java").is_file():
        SUITES.update(M9PlacementSteadyGateTest=6, M9CentreMeteringTest=3)
    preview_tests = args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview"
    if (preview_tests / "M9DisplayEaseTest.java").is_file():
        SUITES.update(M9DisplayEaseTest=5, M9AeLockTest=8)
        # 3.52-3.59 only; 3.60 removes "Settle, then meter" and its automatic AE hold.
        if (preview_tests / "M9SettleMeterTest.java").is_file():
            SUITES.update(M9SettleMeterTest=2, M9AeLockAutomaticTest=4)
    if (preview_tests / "M9MotionHoldTest.java").is_file():
        SUITES["M9MotionHoldTest"] = 6
    timing_suite = preview_tests / "M9MeterTimingTest.java"
    if timing_suite.is_file():
        timing_text = timing_suite.read_text()
        SUITES["M9MeterTimingTest"] = (19 if "monochromHasItsOwnProbeAndTheM9Cadence" in timing_text
                                       else 16 if "ceilingLightToDarkRoomLandsOnTheRightExposure" in timing_text else 13)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/M9AutoIsoRuleTest.java").is_file():
        SUITES["M9AutoIsoRuleTest"] = 12
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/M9ZoomTest.java").is_file():
        SUITES["M9ZoomTest"] = 7
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/M9ZoomHoldTest.java").is_file():
        SUITES["M9ZoomHoldTest"] = 4
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/M9ZoomWheelScaleTest.java").is_file():
        SUITES["M9ZoomWheelScaleTest"] = 8
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/M9CameraPickerTest.java").is_file():
        SUITES.update({"M9CameraPickerTest": 3, "M9OverlayLayoutTest": 3,
                       "M9OverlayPolicyTest": 7, "MonoImageProfilesTest": 10})
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/M9ZoomMetadata368Test.java").is_file():
        SUITES.update({"M9ZoomMetadata368Test": 4, "M9DngCrop368Test": 5})
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/renderprofile/CameraPortsTest.java").is_file():
        SUITES["CameraPortsTest"] = 4
    switch_tests = args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/RendererSwitchLifecycleTest.java"
    if switch_tests.is_file() and "checkManualRail" in switch_tests.read_text():
        SUITES["RendererSwitchLifecycleTest"] = 6
    if switch_tests.is_file() and "compactExposureAndSheetUseTheSameCameraAndShutter" in switch_tests.read_text():
        SUITES["RendererSwitchLifecycleTest"] = 7
    if switch_tests.is_file() and "m10rOpensAfterSelectionAndAgainOnRecreation" in switch_tests.read_text():
        SUITES["RendererSwitchLifecycleTest"] = 8
    if (switch_tests.parent / "M10RTrackingPreviewTest.java").is_file():
        SUITES["M10RTrackingPreviewTest"] = 5
    if switch_tests.is_file() and "checkZoomPane" in switch_tests.read_text():
        SUITES["MonoProfilesUiTest"] = 2
    memory_suite = preview_tests / "M9MeterMemoryTest.java"
    if memory_suite.is_file():
        memory_text = memory_suite.read_text()
        SUITES["M9MeterMemoryTest"] = (13 if "wanderingPhoneExposureStillHoldsOnceTheAimIsSteady" in memory_text
                                       else 12 if "tenHertzHandTremorStillCountsAsSettled" in memory_text else 11)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/M10RBenchmarkInferenceTest.java").is_file():
        SUITES.update(
            M10RBenchmarkInferenceTest=6,
            M10RBenchmarkRunnerTest=23,
            M10RDngHandoffTest=6,
            M10RSaveBenchmarkTest=5,
            M10RTrackingPreviewTest=6,
        )
    if (args.source / "app/src/main/java/com/particlesdevs/photoncamera/ui/camera/M10RSceneSearchCadence.java").is_file():
        SUITES.update(
            M10RBenchmarkRunnerTest=29,
            M10RDngHandoffTest=6,
            M10RHeadSearchLoadTest=5,
            M10RSaveBenchmarkTest=6,
            M10RSceneSearchCadenceTest=4,
            M10RTrackingPreviewTest=7,
        )
    if (args.source / "app/src/main/java/com/particlesdevs/photoncamera/control/subject/SceneSearchRejection.java").is_file():
        SUITES.update(M10RBenchmarkRunnerTest=33, M10RSceneSearchCadenceTest=7)
    if (args.source / "app/src/main/java/com/particlesdevs/photoncamera/m9/render/M10RPairMemory.java").is_file():
        SUITES.update(
            M10RBenchmarkRunnerTest=41,
            M10RDngHandoffTest=13,
            M10RSaveBenchmarkTest=7,
            M10RJpegBenchmarkUiTest=5,
        )
    handoff_tests = args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RDngHandoffTest.java"
    if handoff_tests.is_file() and "fullDngOnlyFollowerDoesNotActivateLiveJpegOverlap" in handoff_tests.read_text():
        SUITES.update(M10RDngHandoffTest=28)
    # TONEPLACEMENT412: the M9 colour exposure placement and the live measurement it reads.
    if (preview_tests / "M9TonePlacement412Test.java").is_file():
        SUITES.update(M9TonePlacement412Test=11, M9PreviewBrightnessTest=13)
    # METERLEVEL413: the photo lands on the planned exposure (meter timing level).
    if (preview_tests / "M9MeterLevel413Test.java").is_file():
        SUITES.update(M9MeterLevel413Test=7)
    # LIVEBIAS414: the live reading moved into the photo renderer's terms.
    if (preview_tests / "M9LiveBias414Test.java").is_file():
        SUITES.update(M9LiveBias414Test=6)
    if (preview_tests.parent / "M9WhiteBalance415Test.java").is_file():
        SUITES.update(M9WhiteBalance415Test=7)
    # DATASHEETCOLOUR416: optional M9 data-sheet sensor colour, off by default.
    if (preview_tests.parent / "render/M9DataSheetColour416Test.java").is_file():
        SUITES.update(M9DataSheetColour416Test=5)
    # CHARTCOLOUR417: optional M10-R chart colour, off by default.
    chart_tests = preview_tests.parent.parent / "m10r/M10RChartColour417Test.java"
    if chart_tests.is_file():
        # M10RLOOKFIXED430 and M10RCHARTOFF431: no switch; its two switch tests were removed in 4.30.
        SUITES.update(M10RChartColour417Test=5 if "offByDefaultAndWhenUnreadable" in chart_tests.read_text() else 3)
    # GOLDENBROWNS418: optional M9 golden-browns adjustment, off by default.
    golden_tests = preview_tests.parent / "render/M9GoldenBrowns418Test.java"
    if golden_tests.is_file():
        # GOLDENHALF429: half strength; adds the 7-degree tests for photo, fallback and live view.
        SUITES.update(M9GoldenBrowns418Test=9 if "halfStrengthSince429InPhotoFallbackAndLiveView" in golden_tests.read_text() else 7)
    # LAMPWHITE419: optional M9 lamp white for auto white balance, off by default.
    lamp_tests = preview_tests.parent / "render/M9LampWhite419Test.java"
    if lamp_tests.is_file():
        # LAMPWHITE420 adds the measured M9 fade and the brightness guard tests.
        SUITES.update(M9LampWhite419Test=12 if "aSunlitWarmSceneIsNotTakenForLampLight" in lamp_tests.read_text() else 10)
    # KELVINTABLE421: optional M9 firmware Kelvin table for manual Kelvin white balance, off by default.
    if (preview_tests.parent / "M9KelvinTable421Test.java").is_file():
        SUITES.update(M9KelvinTable421Test=6)
    # PHONETINT422: optional learned phone tint correction for presets and Kelvin values, off by default.
    tint_tests = preview_tests.parent / "M9PhoneTint422Test.java"
    if tint_tests.is_file():
        # PHONETINT427: always on from three readings; adds the three-reading and menu tests.
        SUITES.update(M9PhoneTint422Test=10 if "threeReadingsAreEnoughAndOneFooledReadingIsIgnored" in tint_tests.read_text() else 8)
    # ORANGES423: optional M9 oranges turn, off by default.
    if (preview_tests.parent / "render/M9Oranges423Test.java").is_file():
        SUITES.update(M9Oranges423Test=7)
    # AUTOWHITE424: optional M9 auto white estimator, off by default.
    if (preview_tests.parent / "render/M9AutoWhite424Test.java").is_file():
        SUITES.update(M9AutoWhite424Test=11)
    # AUTOSET425: lamp white self-check and the one-time auto white setup.
    if (preview_tests.parent / "render/M9LampCheck425Test.java").is_file():
        SUITES.update(M9LampCheck425Test=7)
    # SCENEWHITE426: auto white chosen by the scene.
    if (preview_tests.parent / "render/M9SceneWhite426Test.java").is_file():
        SUITES.update(M9SceneWhite426Test=8)
    # LOOKFIXED428: M9 sensor colour, golden browns and oranges always on, no switches.
    if (preview_tests.parent / "render/M9LookFixed428Test.java").is_file():
        SUITES.update(M9LookFixed428Test=2)
    # M10RLOOKFIXED430: M10-R chart colour always on, no switch.
    if (preview_tests.parent.parent / "m10r/M10RLookFixed430Test.java").is_file():
        SUITES.update(M10RLookFixed430Test=2)
    # M10RCHARTOFF431: M10-R chart colour never applied, no switch (replaces M10RLookFixed430Test).
    if (preview_tests.parent.parent / "m10r/M10RChartOff431Test.java").is_file():
        SUITES.update(M10RChartOff431Test=3)
    # M9LAMPWARMTH432: lamp warmth refitted on neutral grey-card patches.
    if (preview_tests.parent / "render/M9LampWarmth432Test.java").is_file():
        SUITES.update(M9LampWarmth432Test=3)
    # MONOGREY433: Monochrom daylight grey weights from two real M Monochrom charts.
    if (preview_tests.parent.parent / "monochrom/render/MonoGrey433Test.java").is_file():
        SUITES.update(MonoGrey433Test=5)
    # MONOMETERLEVEL434: the Monochrom photo lands on its planned exposure (realign on settle).
    if (preview_tests / "MonoMeterLevel434Test.java").is_file():
        SUITES.update(MonoMeterLevel434Test=5)
    # MONOCENTREMETER435: Monochrom meters centre-weighted like the M9 body.
    if (preview_tests / "MonoCentreMetering435Test.java").is_file():
        SUITES.update(MonoCentreMetering435Test=5)
    pause_tests = preview_tests.parent.parent / "ui/camera/GalleryPauseLifecycleTest.java"
    if pause_tests.is_file() and "resumeReclaimsClearedControllerBeforePreview" in pause_tests.read_text():
        SUITES.update(GalleryPauseLifecycleTest=7)
    if (preview_tests.parent.parent / "m10r/M10RShading437Test.java").is_file():
        SUITES.update(M10RShading437Test=10)
    if (preview_tests.parent / "ZoomSteps438Test.java").is_file():
        SUITES.update(ZoomSteps438Test=7, PinchZoom438Test=4, PreviewZoom438Test=5, ZoomWheelTouch438Test=4)
    if (preview_tests.parent.parent / "settings/AutoLens439Test.java").is_file():
        SUITES.update(AutoLens439Test=3)
    if (preview_tests.parent.parent / "capture/ContinuousZoom440Test.java").is_file():
        SUITES.update(ContinuousZoom440Test=8, OpticalHandoff440Test=4, AutoLens439Test=5)
    if (preview_tests.parent.parent / "ui/camera/views/viewfinder/BlurTargetSizeTest.java").is_file():
        SUITES.update(BlurTargetSizeTest=6)
    if (preview_tests.parent.parent / "gallery/compare/ComparisonSyncTest.java").is_file():
        SUITES.update(ComparisonSyncTest=12)
    if (preview_tests.parent.parent / "gallery/viewmodel/GalleryDetails443Test.java").is_file():
        SUITES.update(ExifDescriptionDecoderTest=4, GalleryDetails443Test=4, DngTagsTest=8,
                      ExifHistogramRequestTest=7, GalleryThumbnailThreadTest=9)
    if (preview_tests.parent.parent / "crash/CrashRecoveryTest.java").is_file():
        SUITES.update(CrashRecoveryTest=16)
    if (switch_tests.parent / "M9AccentTest.java").is_file():
        SUITES.update(M9AccentTest=5, M9ShootingControlsTest=8)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/util/RecentLogBufferTest.java").is_file():
        SUITES.update(RecentLogBufferTest=6, RecentLogShareTest=5)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/render/ConverterLoggingTest.java").is_file():
        SUITES.update(ConverterLoggingTest=3)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/app/GalleryLauncherTest.java").is_file():
        SUITES.update(GalleryLauncherTest=2, ExposureLoggingTest=2)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/AdaptiveLensSwitchTest.java").is_file():
        SUITES.update(AdaptiveLensSwitchTest=10, RawSizeCompatibilityTest=33)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/api/VendorRangeKeysTest.java").is_file():
        SUITES.update(AdaptiveLensSwitchTest=13, TouchFocusHandoverTest=40,
                      VendorRangeKeysTest=4, SessionAudit448ATest=4)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/StillSweep448BTest.java").is_file():
        SUITES.update(StillSweep448BTest=7, LensDraw448BTest=6, OpticalHandoff440Test=8)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/DirectedSweep448CTest.java").is_file():
        SUITES.update(DirectedSweep448CTest=9, LensLog448CTest=2, OpticalHandoff440Test=10)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/LogicalRawPlan448DTest.java").is_file():
        SUITES.update(LogicalRawPlan448DTest=8, LogicalRawMenu448DTest=2)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/PhysicalRawPlan448ETest.java").is_file():
        SUITES.update(PhysicalRawPlan448ETest=10)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/SwitchCalibration448FTest.java").is_file():
        SUITES.update(SwitchCalibration448FTest=11)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/LiveZoom448GTest.java").is_file():
        SUITES.update(LiveZoom448GTest=13)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/NativePreview448HTest.java").is_file():
        SUITES.update(NativePreview448HTest=17)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/IndependentZoom448ITest.java").is_file():
        SUITES.update(IndependentZoom448ITest=15)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/ZoomSweep448JTest.java").is_file():
        SUITES.update(ZoomSweep448JTest=8, DeferredRaw448JTest=10, LensReopen448JTest=3)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/LiveFraming448KTest.java").is_file():
        SUITES.update(LiveFraming448KTest=12, SessionRaw448KTest=11, FocusTiming448KTest=3)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/PreviewHandoff448LTest.java").is_file():
        SUITES.update(PreviewHandoff448LTest=13, ZoomLayers448LTest=3)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RAutoWhite449Test.java").is_file():
        SUITES.update(M10RAutoWhite449Test=12)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPreviewWb450Test.java").is_file():
        SUITES.update(M10RPreviewWb450Test=12)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPreviewContinuity451Test.java").is_file():
        SUITES.update(M10RPreviewContinuity451Test=18)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RNeutral452Test.java").is_file():
        SUITES.update(M10RNeutral452Test=15)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RWarm453Test.java").is_file():
        SUITES.update(M10RWarm453Test=21)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RDaylight454Test.java").is_file():
        SUITES.update(M10RDaylight454Test=12)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RShade455Test.java").is_file():
        SUITES.update(M10RShade455Test=18)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RDaylight456Test.java").is_file():
        SUITES.update(M10RDaylight456Test=19)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RMixedLight458Test.java").is_file():
        SUITES.update(M10RMixedLight458Test=7)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RRange459Test.java").is_file():
        SUITES.update(M10RRange459Test=6)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RCct460Test.java").is_file():
        SUITES.update(M10RCct460Test=6)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPreviewTrial461Test.java").is_file():
        SUITES.update(M10RPreviewTrial461Test=12, M10RTemporal461Test=20)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10ROptionC462Test.java").is_file():
        SUITES.update(M10ROptionC462Test=12)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RLeica464Test.java").is_file():
        SUITES.update(M10RLeica464Test=11)
    if (args.source / "app/src/main/java/com/particlesdevs/photoncamera/m9/render/M9LampTest467.java").is_file():
        SUITES.update(M9LampTest467Test=8)
        # 4.74 (M9SETTINGSFIXED474) removes the lamp, yellow and backlight menu suites with their switches.
        if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9LampMenu467Test.java").is_file():
            SUITES.update(M9LampMenu467Test=2)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9Compare466Test.java").is_file():
        SUITES.update(M9Compare466Test=9)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RAutoCal465Test.java").is_file():
        SUITES.update(M10RAutoCal465Test=16)
    yellow_suite = args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9YellowFix468Test.java"
    if yellow_suite.is_file():
        # 4.72 adds the Lab hue check for the refitted lift; 4.74 drops the three comparison tests
        # and adds one always-on test.
        yellow_text = yellow_suite.read_text()
        if "alwaysOnSince474" in yellow_text:
            SUITES.update(M9YellowFix468Test=11)
        else:
            SUITES.update(M9YellowFix468Test=13 if "liftKeepsTheHueOfEveryYellowItRaises" in yellow_text else 12)
        if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9YellowMenu468Test.java").is_file():
            SUITES.update(M9YellowMenu468Test=2)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9Backlight469Test.java").is_file():
        SUITES.update(M9Backlight469Test=10)
        if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9BacklightMenu469Test.java").is_file():
            SUITES.update(M9BacklightMenu469Test=2)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9Backlight470Test.java").is_file():
        SUITES.update(M9Backlight470Test=3)
    plain_suite = args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9PlainMeter471Test.java"
    if plain_suite.is_file():
        # 4.74 drops the menu test with the switch.
        SUITES.update(M9PlainMeter471Test=9 if "bothM9MenusOfferOneSwitchOffByDefault" in plain_suite.read_text() else 8,
                      M9LiveDisplay471Test=7)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/crash/NativeCrashEvidence473Test.java").is_file():
        SUITES.update(NativeCrashEvidence473Test=9, M9LocalLogCopy473Test=3, OpenMpCopies473Test=3)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9SettingsFixed474Test.java").is_file():
        SUITES.update(M9SettingsFixed474Test=5)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9LatePair475Test.java").is_file():
        SUITES.update(M9LatePair475Test=8)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9GpuNoise476Test.java").is_file():
        SUITES.update(M9GpuNoise476Test=7)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/PhotoSaveService479Test.java").is_file():
        SUITES.update(PhotoSaveService479Test=4)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RWhiteTest480Test.java").is_file():
        SUITES.update(M10RWhiteTest480Test=13, M10RWhiteTestMenu480Test=2)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RWhiteFix481Test.java").is_file():
        SUITES.update(M10RWhiteFix481Test=13, M10RWhiteFixMenu481Test=2)
        # WHITE485: the fix is the Auto white. Its switch, second JPEG and their tests are gone.
        if not (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RWhiteFixMenu481Test.java").is_file():
            SUITES.pop('M10RWhiteFixMenu481Test')
            SUITES.update(M10RWhiteFix481Test=11)
    # BACKLIGHT483: optional M10-R backlit exposure, and the M10-R exposure record.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RBacklight483Test.java").is_file():
        SUITES.update(M10RBacklight483Test=14, M10RBacklightViewfinder483Test=7)
    # LATEPAIR484: the M10-R live meter at 50 MP.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RLatePair484Test.java").is_file():
        SUITES.update(M10RLatePair484Test=6, M10RFullResMeter484Test=10)
    # QUICKPREVIEW487 and JPEGSTRIPS487.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/QuickPreview487Test.java").is_file():
        SUITES.update(QuickPreview487Test=13, QuickPreviewScreen487Test=10, StripJpeg487Test=6)
    # SWITCHSAVE488: the camera can change while photos are saving.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/RenderTurn488Test.java").is_file():
        SUITES.update(RenderTurn488Test=3, RestartWait488Test=1, QuickPreview487Test=15)
        SUITES["RendererSwitchLifecycleTest"] += 1
    # MONORUNS491: the Java pieces around the one-pass Monochrom render.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/monochrom/export/MonoRuns491Test.java").is_file():
        SUITES.update(MonoRuns491Test=2)
    # M9STEPS492: the native M9 steps' fallbacks, and OpenMP's idle time.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9Steps492Test.java").is_file():
        SUITES.update(M9Steps492Test=4, OpenMpIdle492Test=2)
    # DNGLOOK493: the look and opening exposure of a RAW that received less sensitivity than it asked for.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/DngLookPush493Test.java").is_file():
        SUITES.update(DngLookPush493Test=3)
    # SHUTTER494: the photograph's request built during the focus wait, and its records written after it is sent.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/ShutterRequest494Test.java").is_file():
        SUITES.update(ShutterRequest494Test=11, ShutterTiming494Test=4, CaptureAudit494Test=4,
                      M10RShutterTimes494Test=1, MonoDngPublishing494Test=1)
    # SAFPROBE495: one name asked of the phone's storage. MONOMEASURE495: Monochrom's measurements on several cores.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/util/SafChildProbe495Test.java").is_file():
        SUITES.update(SafChildProbe495Test=4, DiagnosticSafWriter495Test=5, MonoDngPublicWriter495Test=5,
                      MonoMeasure495Test=2, ShutterTiming495Test=2)
    # M10RBESIDE496: work beside the M10-R render. M10RAmazeBorders: the photo's outer 16 pixels from strips.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RBeside496Test.java").is_file():
        SUITES.update(M10RBeside496Test=6, M10RAmazeBorders496Test=2)
    # ZOOMRACE497: two threads set up the lenses while the camera opens.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/ZoomLenses497Test.java").is_file():
        SUITES.update(ZoomLenses497Test=4)
    # JPEGGREY498: grey photos compressed straight from the picture, with their metadata in the file.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/GreyStrips498Test.java").is_file():
        SUITES.update(GreyStrips498Test=9, MonoExif498Test=2)
    # RAWSAVE499 and JPEGDETAILS499: RAWs written around their samples, and M10-R JPEGs with their details.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/DngAround499Test.java").is_file():
        SUITES.update(DngAround499Test=5, M10RDngLookTest=8, StripJpeg487Test=10, M9DngProfileStagingTest=4)
    # M9WRITEONCE500 and M9AHEAD500: M9 JPEGs written once, and what is done while the cores are free.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9Ahead500Test.java").is_file():
        SUITES.update(M9WriteOnce500Test=8, M9Ahead500Test=7)
    # PHONEBOOST501 and JPEGDATE501: dark scenes in M10-R and Monochrom, and when an M10-R photo was taken.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/parameters/PhoneBoost501Test.java").is_file():
        SUITES.update(PhoneBoost501Test=4, M10RPhoneBoost501Test=8, M10RPhotoDate501Test=2, MonoPlanObservationTest=38)
    # FOCUSSTEADY502: when the shutter waits for the camera's focus answer.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/FocusSteady502Test.java").is_file():
        SUITES.update(FocusSteady502Test=15, GyroTurn502Test=6, GyroSamples502Test=1)
    # MONOM9METER503, FRESHREADING503 and VIEWFINDERPAUSE503.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/monochrom/preview/MonoM9Meter503Test.java").is_file():
        SUITES.update(MonoM9Meter503Test=14, ViewfinderPause503Test=10, M10RFullResMeter484Test=12)
    # M9GREENLEAN504: a small green cast taken out of M9's Auto white in dim light.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9GreenLean504Test.java").is_file():
        SUITES.update(M9GreenLean504Test=14)
    # M9GREENDARK505: more of it in near darkness.
    if "M9GREENDARK505" in (args.source / "app/src/main/java/com/particlesdevs/photoncamera/m9/render/M9GreenLean504.java").read_text():
        SUITES.update(M9GreenLean504Test=16)
    # M9GREENGREYS507: with fewer greys there.
    if "M9GREENGREYS507" in (args.source / "app/src/main/java/com/particlesdevs/photoncamera/m9/render/M9GreenLean504.java").read_text():
        SUITES.update(M9GreenLean504Test=18)
    # M9VIEWFLOOR508: the M9 viewfinder's white in near darkness.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/M9LampWhiteProbe508Test.java").is_file():
        SUITES.update(M9LampWhiteProbe508Test=2, M9LiveDisplay471Test=12, M9LampWhite419Test=15, M9GreenLean504Test=19)
    # M9BESIDE509: a noise step that is done is not done again.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9Beside509Test.java").is_file():
        SUITES.update(M9Beside509Test=3)
    # M10RSKINLOOK506: M10-R skin, reds and greens as a real M10-R records them.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RSkinLook506Test.java").is_file():
        SUITES.update(M10RSkinLook506Test=9)
    # WHITE510: the M10-R's own white balance presets.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RWhiteBalance510Test.java").is_file():
        SUITES.update(M10RWhiteBalance510Test=16, M10RPhotoDate501Test=3)
    # MONOFILTER511: colour filters in Monochrom mode.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/monochrom/render/MonoFilter511Test.java").is_file():
        SUITES.update(MonoFilter511Test=13, MonoExposureReadinessTest=32, TouchFocusHandoverTest=42)
    # NEARDARK512: one brightness limit in near darkness, at 12 MP and 50 MP.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/NearDark512Test.java").is_file():
        SUITES.update(NearDark512Test=9, MonoM9Meter503Test=16)
    # LIVEWHITE513: a steady M10-R live view on Auto white balance.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RLiveWhite513Test.java").is_file():
        SUITES.update(M10RLiveWhite513Test=7, FocusReadout513Test=4)
    # PRESETLIGHT514: M10-R presets in the light that is there.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPresetLight514Test.java").is_file():
        SUITES.update(M10RPresetLight514Test=13)
    # COLOURSPECKLE515: colour speckle taken out of M9 and M10-R photos.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/ColourSpeckle515Test.java").is_file():
        SUITES.update(ColourSpeckle515Test=7)
    # MONOGRAIN516: softer grain in Monochrom photos, with a switch.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/monochrom/render/MonoGrain516Test.java").is_file():
        SUITES.update(MonoGrain516Test=7)
    # LENS517: M10-R whites on a lens without a registered translation.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RLens517Test.java").is_file():
        SUITES.update(M10RLens517Test=9)
    # M9PRESETLIGHT518 and M9LAMPCEILING518: M9 presets in the light that is there, and a limit on lamp readings.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/M9PresetLight518Test.java").is_file():
        SUITES.update(M9PresetLight518Test=15, M9LampCeiling518Test=5, M10RLensReading518Test=2)
    # M10RPHONECOLOUR519: a measured lens's own colour error taken out of M10-R mode, off unless switched on.
    lens_colour = args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RPhoneColour519Test.java"
    if lens_colour.is_file():
        # LENSCOLOUR525 adds one: the estimate for a lens nobody measured.
        SUITES.update(M10RPhoneColour519Test=13 if "LENSCOLOUR525" in lens_colour.read_text() else 12)
    # M9PHONECOLOUR521: the same in M9 mode, and lamps read as what they are; off unless switched on.
    phone_colour = args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9PhoneColour521Test.java"
    if phone_colour.is_file():
        # M9TRUELIGHT522 adds two tests: the light that is there, in daylight too.
        # M9TRUEDEFAULT523 adds one: a new installation gets it, whatever 5.21 and 5.22 had stored.
        words = phone_colour.read_text()
        SUITES.update(M9PhoneColour521Test=17 if "M9TRUEDEFAULT523" in words else 16 if "M9TRUELIGHT522" in words else 14)
    # M9LAMPDAYLIGHT523: no lamp warmth in light that a measured lens knows to be daylight.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9LampDaylight523Test.java").is_file():
        SUITES.update(M9LampDaylight523Test=8, M9TungstenGuardTest=4)
    # M9NOGUARD524: the Tungsten guard and its tests are gone.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9NoGuard524Test.java").is_file():
        SUITES.update(M9NoGuard524Test=4)
        del SUITES["M9TungstenGuardTest"]
    # LENSCOLOUR525 and LENSMODEL525: one lens correction for all modes, other phones of a measured model, and the estimate.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensColour525Test.java").is_file():
        SUITES.update(LensColour525Test=13, LensModel525Test=6)
    # LENSMATCH526: matching one lens to another. Laying the two photos over each other needs more of OpenCV than CI's machines have
    # and is not covered here (patches/lensmatch526/README.md).
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensMatch526Test.java").is_file():
        SUITES.update(LensMatcher526Test=8, LensMatch526Test=14, LensMatchSession526Test=11, LensMatchFeedback526Test=6, M10RLensMatch526Test=11)
    # LENSEVEN527: a match also evens out white balance and brightness.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensEven527Test.java").is_file():
        SUITES.update(LensEven527Test=14, M10RLensMatch526Test=12, LensMatchSession526Test=12, LensMatchFeedback526Test=7, M9PlainMeter471Test=9, M9LiveDisplay471Test=13, MonoM9Meter503Test=17)
    # M10RMETER528: M10-R mode gets a light meter of its own.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m10r/M10RMeter528Test.java").is_file():
        SUITES.update(M10RMeter528Test=20, M10RBacklightViewfinder483Test=12, M10RRawSaveTest=11)
    # SHAREDLENS529: a match can be shared with other owners of the phone model.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensShared529Test.java").is_file():
        SUITES.update(LensShared529Test=17, LensShareView529Test=6)
    # 5.30: one tap matches all lenses.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensSetup530Test.java").is_file():
        SUITES.update(LensSetup530Test=19, LensSetupSettings530Test=3, LensSetupRunner530Test=4, LensPicture530Test=4, LensSetupSaver530Test=1, LensSetupRig530Test=2, LensSetupScreen530Test=10, LensesDialog530Test=7)
    # 5.31: the lens setup works with ordinary things.
    if (args.source / "app/src/main/res/values/lens_match531.xml").is_file():
        SUITES.update(LensMatcher526Test=13, LensMatchSession526Test=14, LensSetup530Test=20, LensSetupScreen530Test=11)
    # 5.32: the first steps in the app.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/onboarding/Onboarding532Test.java").is_file():
        SUITES.update(Onboarding532Test=11, FirstStart532Test=17, Tips532Test=17, SettingsHelp532Test=8, LibraryQuestion532Test=5)
    # 5.33: a lens whose automatic white is off is matched all the same.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/OwnWhite533Test.java").is_file():
        SUITES.update(OwnWhite533Test=8, LensSetup530Test=21, LensSetupScreen530Test=12)
    # 5.34: a lens setup makes sure that there is enough light.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensLight534Test.java").is_file():
        SUITES.update(LensLight534Test=11, LensSetupScreen530Test=13)
    # 5.35: a matched telephoto keeps the light that the main camera read.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensKeepsLight535Test.java").is_file():
        SUITES.update(LensKeepsLight535Test=24, LensKeepsLight535CameraTest=2)
    # 5.36: M9 photos get what the meter asks for, and a telephoto the finished white of the main camera.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/preview/MeterAnswer536Test.java").is_file():
        SUITES.update(MeterAnswer536Test=19, LensKeepsLight535Test=30, KeepsWhite536Test=5)
    # 5.37: the two lenses' views tell daylight from lamps, and both lights of a match are worked out together.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensSameView537Test.java").is_file():
        SUITES.update(LensSameView537Test=25, SameViewProbe537Test=2, LensMatcher526Test=17, LensMatch526Test=18, LensShared529Test=18, M10RLensMatch526Test=14)
    # 5.38: the tint of the scene goes out of the phone's lens shading map.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensShade538Test.java").is_file():
        SUITES.update(LensShade538Test=25, LensShadeUses538Test=6)
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensShadeView539Test.java").is_file():
        SUITES.update(LensShadeView539Test=28)
    # 5.40: M9 Auto stays neutral up to the M9's own limit for warm light. The rule it replaces is gone with its tests.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/render/M9WarmLimit540Test.java").is_file():
        SUITES.update(M9WarmLimit540Test=15, M9GreenLean504Test=20, M9AutoSet425Test=1, M9LampWhite419Test=11, M9LampWarmth432Test=2)
        for name in ("M9LampCeiling518Test", "M9LampCheck425Test", "M9LampDaylight523Test"):
            SUITES.pop(name, None)
    # 5.41: a wider lens takes the light over from the main camera as well.
    even = args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensEven527Test.java"
    if even.is_file() and "WIDEKEEPS541" in even.read_text():
        SUITES.update(LensEven527Test=15, LensKeepsLight535Test=37, LensSameView537Test=28, KeepsWhite536Test=6)
    # 5.42: viewfinder pictures belong to their lens, and a photograph waits for the first light reading.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/FirstReading542Test.java").is_file():
        SUITES.update(FirstReading542Test=15, M9OwnView542Test=8, M9AveragedView542Test=4)
    # 5.43: the tries of a lens match add up, and the owner says whether it is daylight or lamp light.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensTries543Test.java").is_file():
        SUITES.update(LensTries543Test=23, LensSetup543Test=7, LensSetupScreen530Test=16, LensMatchFeedback526Test=8, LensesDialog530Test=9)
    # 5.44: a switch that keeps the exposure through a lens change; the speckle of a colour.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensExposure544Test.java").is_file():
        SUITES.update(LensExposure544Test=24, KeptExposure544Test=8, M10RKeptExposure544Test=4, LensShared529Test=19)
    # 5.45: a switch that makes a photo's corners as bright as its middle.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensCorners545Test.java").is_file():
        SUITES.update(LensCorners545Test=28, M10RCorners545Test=1)
    # 5.46: the white balance settles sooner after a lens change.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensSooner546Test.java").is_file():
        SUITES.update(LensSooner546Test=8, M9SoonerView546Test=5)
    # 5.47: a lens matched in one light only, in the other one.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensOneLight547Test.java").is_file():
        SUITES.update(LensOneLight547Test=15, M10RLensMatch526Test=15)
    # 5.48: the front camera's name and way up, and phones with less of a calibration.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/api/CameraRoute548Test.java").is_file():
        SUITES.update(CameraRoute548Test=14, PhoneCalibration548Test=14, PictureTurn548Test=6, CameraReturnTest=13)
    # 5.49: no more decisions by the phone's brand.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/capture/RawReader549Test.java").is_file():
        SUITES.update(RawReader549Test=3, CameraRoute548Test=17, LensShadeUses538Test=7)
    # 5.50: matched lenses take over the white of M10-R Auto.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensKeepsM10rWhite550Test.java").is_file():
        SUITES.update(LensKeepsM10rWhite550Test=15, M10RKeepsWhite550Test=8)
    # 5.51: the M9+, a fourth camera.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/m9/M9Plus551Test.java").is_file():
        SUITES.update(M9Plus551Test=6, M9Headroom551Test=8, M9WhiteShift551Test=9, M9Range551Test=10, M9PlusDng551Test=6,
                      FineTune551Test=7, CameraPortsTest=5, M9CameraPickerTest=6, RendererSwitchLifecycleTest=11, SettingsHelp532Test=9)
    # 5.52: two sliders for the fine-tuning, in place of the grid.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/FineTune551Test.java").is_file() and \
            "SLIDERS552" in (args.source / "app/src/main/java/com/particlesdevs/photoncamera/ui/camera/FineTune551.java").read_text():
        SUITES.update(FineTune551Test=10)
    # 5.53: a lens matched in two lights, in the light between them.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensBetween553Test.java").is_file():
        SUITES.update(LensBetween553Test=15)
    # 5.54: the M9's DNG has the corners of its photo.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/processing/M9DngCorners554Test.java").is_file():
        SUITES.update(M9DngCorners554Test=3)
    # 5.55: a matched lens's photo is set by the main camera's photo of the same place.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/lens/LensSameScene555Test.java").is_file():
        SUITES.update(LensSameScene555Test=36, M10RRawSaveTest=12)
    # 5.56: the viewfinder shows it too, and the lens buttons are always there.
    if (args.source / "app/src/test/java/com/particlesdevs/photoncamera/ui/camera/LensRow556Test.java").is_file():
        SUITES.update(LensRow556Test=3, M10RViewScene556Test=1, LensSameScene555Test=44)
    results = args.source / "app/build/test-results/testDebugUnitTest"
    if args.run:
        command = ["bash", "gradlew", ":app:assembleDebug", ":app:testDebugUnitTest"]
        for name in SUITES:
            command.extend(["--tests", "*" + name])
        # Disable incremental/build-cache reuse so CodeQL observes actual compilation.
        command.extend(["--no-daemon", "--max-workers=2", "--no-build-cache", "--rerun-tasks"])
        subprocess.run(command, cwd=args.source, check=True)
    report = verify(results)
    (args.source.parent / "TEST_VERIFICATION.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
