# Archived workflows

312 workflows that main no longer runs, moved here from `.github/workflows/` on 30 November 2026. GitHub only runs workflows in `.github/workflows/`, so nothing here runs. Every file is unchanged.

The two active workflows are `verify-m9cam-current.yml`, which builds, tests and packages the newest version on a branch (it replaces the per-version build workflows), and `publish-m9cam-release.yml`, which publishes each successful main build as a GitHub Release.

Workflows that trigger on research or feature branches still run there: those branches keep their own copies. To run an archived workflow from main again, move it back:

```sh
git mv .github/workflow-archive/<file> .github/workflows/
```

Some old stage scripts refer to their parent workflow by its old path (for example `patches/autoexposurefinish1n/ci.py`); restore that workflow too before rerunning one.

| Kind | Count |
| --- | --- |
| per-version build | 225 |
| sharpness research | 47 |
| research | 22 |
| probe / inspection | 11 |
| other | 7 |

## Per-version build

| File | Name | Triggers | Last changed |
| --- | --- | --- | --- |
| `build-m9cam-afcontinuity1a.yml` | M9Cam 2.73 autofocus continuity | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-aflifecycle1a.yml` | M9Cam 2.74 autofocus lifecycle | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-aftaphandover1a.yml` | M9Cam 2.75 tap/shutter handover | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-aftracking2a.yml` | M9Cam 3.05 Arbitrary Subject AF-C Follow-Through | push (codex/m9-aftracking2a-v3.05); workflow_dispatch | 2026-10-26 |
| `build-m9cam-aftracking3a.yml` | M9Cam 3.06 Multiscale and Occlusion Recovery | push (codex/m9-aftracking3a-v3.06); workflow_dispatch | 2026-10-26 |
| `build-m9cam-aftracking3b.yml` | M9Cam 3.07 Subject-aware Arbitrary AF Assist | push (codex/m9-aftracking3b-v3.07); workflow_dispatch | 2026-10-26 |
| `build-m9cam-aftracking4a.yml` | M9Cam 3.08 Bounded Predictive AF-C | push (codex/m9-aftracking4a-v3.08); workflow_dispatch | 2026-10-26 |
| `build-m9cam-aftracking5a.yml` | M9Cam 3.09 Opt-in Persistent Subject Identity | push (codex/m9-aftracking5a-v3.09); workflow_dispatch | 2026-10-26 |
| `build-m9cam-amazesimd350.yml` | M9Cam 3.50 AMAZESIMD build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-animaleye1a.yml` | M9Cam 3.02 experimental Animal Eye AF | pull_request; workflow_dispatch | 2026-10-26 |
| `build-m9cam-animaleye1b.yml` | M9Cam 3.03 Animal Eye AF source frame ownership | pull_request; workflow_dispatch | 2026-10-26 |
| `build-m9cam-autoeye1a.yml` | M9Cam 3.10 Default Automatic Human Eye AF | push (codex/m9-autoeye1a-v3.10); workflow_dispatch | 2026-10-26 |
| `build-m9cam-autoisorule359.yml` | M9Cam 3.59 AUTOISORULE build, parity, tests and installer | workflow_dispatch | 2026-11-29 |
| `build-m9cam-basishsm1b-meterparity.yml` | Build M9Cam BASISHSM1B METERPARITY1A | push (m9nohdr1a-sourcecal2a-basishsm1b-meterparity1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1c-shadingparity.yml` | Build M9Cam BASISHSM1C SHADINGPARITY1A | push (m9nohdr1a-sourcecal2a-basishsm1c-shadingparity1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1d-rawshadingresidual.yml` | Build M9Cam BASISHSM1D RAWSHADINGRESIDUAL1A | push (m9nohdr1a-sourcecal2a-basishsm1d-rawshadingresidual1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1e-shadingdomain.yml` | Build M9Cam BASISHSM1E SHADINGDOMAIN1A | push (m9nohdr1a-sourcecal2a-basishsm1e-shadingdomain1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1f-shadedtailaudit.yml` | Build M9Cam BASISHSM1F SHADEDTAILAUDIT1A | push (m9nohdr1a-sourcecal2a-basishsm1f-shadedtailaudit1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1g-shadedguard.yml` | Build M9Cam BASISHSM1G SHADEDGUARD1A | push (m9nohdr1a-sourcecal2a-basishsm1g-shadedguard1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1h-shadedguardab.yml` | Build M9Cam BASISHSM1H SHADEDGUARDAB1A | push (m9nohdr1a-sourcecal2a-basishsm1h-shadedguardab1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1i-finalclipaudit.yml` | Build M9Cam BASISHSM1I FINALCLIPAUDIT1A | push (m9nohdr1a-sourcecal2a-basishsm1i-finalclipaudit1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1j-shadedguardcap20ev1a.yml` | Build M9Cam BASISHSM1J SHADEDGUARDCAP20EV1A | push (m9nohdr1a-sourcecal2a-basishsm1j-shadedguardcap20ev1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1k-shadedtailspatial1a.yml` | Build M9Cam BASISHSM1K SHADEDTAILSPATIAL1A | push (m9nohdr1a-sourcecal2a-basishsm1k-shadedtailspatial1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1l-shadinglumadecomp1a.yml` | Build M9Cam BASISHSM1L SHADINGLUMADECOMP1A | push (m9nohdr1a-sourcecal2a-basishsm1l-shadinglumadecomp1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1m-shadingalphasweep1a.yml` | Build M9Cam BASISHSM1M SHADINGALPHASWEEP1A | push (m9nohdr1a-sourcecal2a-basishsm1m-shadingalphasweep1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1n-shadinglumanorm1a.yml` | Build M9Cam BASISHSM1N SHADINGLUMANORM1A | push (m9nohdr1a-sourcecal2a-basishsm1n-shadinglumanorm1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1o-lumanorm030accept1a.yml` | Build M9Cam BASISHSM1O LUMANORM030ACCEPT1A | push (m9nohdr1a-sourcecal2a-basishsm1o-lumanorm030accept1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-curvedomain1a.yml` | Build M9Cam BASISHSM1P CURVEDOMAIN1A | push (m9nohdr1a-sourcecal2a-basishsm1p-curvedomain1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-curvedomain1b-neutralaxis1a.yml` | Build M9Cam BASISHSM1P CURVEDOMAIN1B NEUTRALAXIS1A | push (m9nohdr1a-sourcecal2a-basishsm1p-curvedomain1b-neutralaxis1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-curvedomain1c-upstreamaxis1a.yml` | Build M9Cam BASISHSM1P CURVEDOMAIN1C UPSTREAMAXIS1A | push (m9nohdr1a-sourcecal2a-basishsm1p-curvedomain1b-upstreamaxis1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-demosaicab1a.yml` | Build M9Cam BASISHSM1P DEMOSAICAB1A | push (m9nohdr1a-sourcecal2a-basishsm1p-demosaicab1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-demosaicmhc1a.yml` | Build M9Cam BASISHSM1P DEMOSAICMHC1A | push (m9nohdr1a-sourcecal2a-basishsm1p-demosaicmhc1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-demosaicmhcneutral1a-frozen1a.yml` | Build M9Cam BASISHSM1P DEMOSAICMHCNEUTRAL1A FROZEN1A | push (m9nohdr1a-sourcecal2a-basishsm1p-demosaicmhcneutral1a-frozen1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-demosaicmhcneutral1a.yml` | Build M9Cam BASISHSM1P DEMOSAICMHCNEUTRAL1A | push (m9nohdr1a-sourcecal2a-basishsm1p-demosaicmhcneutral1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-nativesource1a.yml` | Build M9Cam BASISHSM1P NATIVESOURCE1A | push (m9nohdr1a-sourcecal2a-basishsm1p-nativesource1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-satdomain1a.yml` | Build M9Cam BASISHSM1P SATDOMAIN1A | push (m9nohdr1a-sourcecal2a-basishsm1p-satdomain1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-skychroma1a.yml` | Build M9Cam BASISHSM1P SKYCHROMA1A | push (m9nohdr1a-sourcecal2a-basishsm1p-skychroma1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-skydown1a.yml` | Build M9Cam BASISHSM1P SKYDOWN1A-FIX1 | push (m9nohdr1a-sourcecal2a-basishsm1p-skydown1a-fix1); workflow_dispatch | 2026-10-04 |
| `build-m9cam-basishsm1p-skysat1a.yml` | Build M9Cam BASISHSM1P SKYSAT1A | push (m9nohdr1a-sourcecal2a-basishsm1p-skysat1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-bridgeprobe.yml` | Build M9Cam BASISHSM1A | push (m9nohdr1a-sourcecal2a-basishsm1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-capturecolor1a.yml` | Build M9Cam 2.07 CAPTURECOLOR1A metadata diagnostic | push (research/m9-capturecolor1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-capturefreeze1a.yml` | Build M9Cam 2.26 CAPTUREFREEZE1A | push (research/m9-capturefreeze1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-capturerequest1a.yml` | Build M9Cam 2.20 CAPTUREREQUEST1A | push (research/m9-capturerequest1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-cctguard1a.yml` | M9Cam 2.90 custom colour validation | pull_request; workflow_dispatch | 2026-10-15 |
| `build-m9cam-centremeter351.yml` | M9Cam 3.51 CENTREMETER build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-cfaabstract1b-ultrawide1a.yml` | Build M9Cam CFAABSTRACT1B ULTRAWIDE1A | push (research/cfaabstract1b-ultrawide1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-cfaauthority1a-ultrawide1b.yml` | Build M9Cam CFAAUTHORITY1A ULTRAWIDE1B | push (research/cfaauthority1a-ultrawide1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-cobaltrolepurge1a-nativefirmware1a.yml` | Build M9Cam COBALTROLEPURGE1A NATIVEFIRMWARE1A | push (research/cobaltrolepurge1a-nativefirmware1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-contrastmenu1a.yml` | Build M9Cam 2.27 CONTRASTMENU1A | push (research/m9-contrastmenu1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-deviceport1a-cfaabstract1a.yml` | Build M9Cam DEVICEPORT1A CFAABSTRACT1A | push (research/deviceport1a-cfaabstract1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-diagexport1a.yml` | M9Cam 2.93 diagnostic export | pull_request; workflow_dispatch | 2026-10-16 |
| `build-m9cam-diagindex1a.yml` | M9Cam 2.95 diagnostic directory index | pull_request; workflow_dispatch | 2026-10-16 |
| `build-m9cam-diagsaf1b.yml` | M9Cam 2.94 diagnostic SAF lookup | pull_request; workflow_dispatch | 2026-10-16 |
| `build-m9cam-digitalzoom361.yml` | M9Cam 3.61 DIGITALZOOM build, parity, tests and installer | workflow_dispatch | 2026-11-29 |
| `build-m9cam-dngcolormeta1a.yml` | Build M9Cam 2.16 DNGCOLORMETA1A | push (research/m9-dngcolormeta1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-dngexport1b.yml` | Build M9Cam 2.12 DNGEXPORT1B | push (research/m9-dngexport1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-dngnoisemeta1a.yml` | Build M9Cam 2.14 DNGNOISEMETA1A | push (research/m9-dngnoisemeta1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-dngnoisestage1a.yml` | Build M9Cam 2.15 DNGNOISESTAGE1A | push (research/m9-dngnoisestage1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-dngphysicalmeta1a-setuptrace1a.yml` | Build M9Cam DNGPHYSICALMETA1A SETUPTRACE1A | push (research/dngphysicalmeta1a-setuptrace1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-dngprofile1a.yml` | Build M9Cam 2.17 DNGPROFILE1A | push (research/m9-dngprofile1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-dngprofile1b.yml` | Build M9Cam 2.18 DNGPROFILE1B | push (research/m9-dngprofile1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-dngrawpair1a.yml` | Build M9Cam 2.19 DNGRAWPAIR1A | push (research/m9-dngrawpair1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-dngstage1a.yml` | Build M9Cam 2.13 DNGSTAGE1A | push (research/m9-dngstage1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-exactpatchclip1b.yml` | Build M9Cam 2.05 EXACTPATCHCLIP1B | push (research/m9-tap-exactpatchclip1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-exactperf1a.yml` | M9Cam 3.43 EXACTPERF1A build, parity, tests and installer | workflow_dispatch | 2026-11-27 |
| `build-m9cam-fastrecover357.yml` | M9Cam 3.57 FASTRECOVER build, parity, tests and installer | workflow_dispatch | 2026-11-29 |
| `build-m9cam-focusanimal1a.yml` | M9Cam 2.99 Cat/Dog AF on verified Eye AF | pull_request; workflow_dispatch | 2026-10-26 |
| `build-m9cam-focusanimal1b.yml` | M9Cam 3.00 Pet AF inference and diagnostic correction | pull_request; workflow_dispatch | 2026-10-26 |
| `build-m9cam-focusanimal1c.yml` | M9Cam 3.01 Pet AF recoverable preview sampling | pull_request; workflow_dispatch | 2026-10-26 |
| `build-m9cam-focuscontrol1a.yml` | M9Cam 3.04 Focus Areas subject scope and HAL state | push (codex/focuscontrol1a-areas-subject-afstate); workflow_dispatch | 2026-10-26 |
| `build-m9cam-focusoverlay1a.yml` | M9Cam 3.11 Balanced Extended Focus Ticks | push (codex/m9-focusoverlay1a-balanced-ticks); workflow_dispatch | 2026-10-26 |
| `build-m9cam-focusoverlay1b.yml` | M9Cam 3.12 Eye-Local Balanced Extended Ticks | push (codex/m9-focusoverlay1b-eye-size-v3.12); workflow_dispatch | 2026-10-27 |
| `build-m9cam-focuspoint1a.yml` | M9Cam 2.78 focus point alignment | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-focussubject1a.yml` | M9Cam 2.98 FOCUSSUBJECT1B false-positive eye admission | pull_request; workflow_dispatch | 2026-10-26 |
| `build-m9cam-focustrack1a.yml` | M9Cam 2.72 tap-to-track autofocus | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-gallerypause1a.yml` | M9Cam 2.88 gallery pause crash fix | pull_request; workflow_dispatch | 2026-10-12 |
| `build-m9cam-hsmab1a-sameraw-bank.yml` | Build M9Cam HSMAB1A SAMERAW BANK | push (research/m9nativehsm1a-sameraw-ab); workflow_dispatch | 2026-10-04 |
| `build-m9cam-hsmbypass1a-sameraw.yml` | Build M9Cam HSMBYPASS1A SAMERAW | push (research/m9nativehsm1a-sameraw-ab); workflow_dispatch | 2026-10-04 |
| `build-m9cam-jpegperf346.yml` | M9Cam 3.46 JPEGPERF build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-jpegperf347.yml` | M9Cam 3.48 JPEGSTORE build, parity, tests and installer | push (codex/m9cam-3.47-jpeg-performance); workflow_dispatch | 2026-11-27 |
| `build-m9cam-jpegperf349.yml` | M9Cam 3.49 JPEGPERF build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-m9amazeperf1a-parallel-periphery.yml` | Build M9Cam M9AMAZEPERF1A PARALLEL PERIPHERY | push (research/m9-amazeperf1a-parallel-periphery); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1a.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1A | push (research/m9-autoexposure-finish1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1b.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1B | push (research/m9-autoexposure-finish1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1c.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1C | push (research/m9-autoexposure-finish1c); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1d.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1D | push (research/m9-autoexposure-finish1d); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1e.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1E | push (research/m9-autoexposure-finish1e); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1f.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1F | push (research/m9-autoexposure-finish1f); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1g-softanchor1a.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1G SOFTANCHOR1A | push (research/m9-autoexposure-finish1g-softanchor1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1h-fieldownership1a-fastacquire1a.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1H FIELDOWNERSHIP1A FASTACQUIRE1A | push (research/m9-autoexposure-finish1h-fieldownership1a-fastacquire1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1i-fastacquire1b-safe075.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1I FASTACQUIRE1B SAFE075 | push (research/m9-autoexposure-finish1i-fastacquire1b-safe075); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1j.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1J BODYLOCKRELEASE1A | push (research/m9-autoexposurefinish1j-bodylockrelease1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1k.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1K BGQUAL HIGHLIGHTRET | push (research/m9-autoexposurefinish1k-highlightretain1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1l.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1L OPENANCHORBAL1A | push (research/m9-autoexposurefinish1l-openanchorbalance1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1m.yml` | Build M9Cam M9AUTOEXPOSUREFINISH1M HIGHLIGHTGRANDFATHER1A | push (research/m9-autoexposurefinish1m-highlightgrandfather1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9autoexposurefinish1n.yml` | Build M9Cam FINISH1N BODYQUAL SUBJECTHEADROOM | push (research/m9-bodyqual1a-subjectheadroom1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9colorperf1a-persistentblocks.yml` | Build M9Cam M9COLORPERF1A PERSISTENTBLOCKS EXACT | push (research/m9-colorperf1a-persistentblocks); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9colorperf1b-targetactive.yml` | Build M9Cam M9COLORPERF1B TARGETACTIVE EXACT | push (research/m9-colorperf1b-targetactive); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9colorperfrollback1a.yml` | Build M9Cam M9COLORPERFROLLBACK1A PERF3I EXACT | push (research/m9-colorperfrollback1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9colourtrial1c.yml` | Build M9Cam M9COLOURTRIAL1C | push (research/m9-colourtrial1c); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9colourtrial1d.yml` | Build M9Cam M9COLOURTRIAL1D | push (research/m9-colourtrial1d); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9colourtrial1e.yml` | Build M9Cam M9COLOURTRIAL1E | push (research/m9-colourtrial1e); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9detail1h.yml` | Build M9Cam M9DETAIL1H | pull_request; workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9exposureplan1a.yml` | Build M9Cam M9EXPOSUREPLAN1A | push (research/m9exposureplan1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9exposureplan1b.yml` | Build M9Cam M9EXPOSUREPLAN1B | push (research/m9exposureplan1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9exposureplan1c.yml` | Build M9Cam M9EXPOSUREPLAN1C | push (research/m9exposureplan1c-evfloor); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1a-photonshader.yml` | Build M9Cam M9LIVEGL1A Photon Shader | pull_request; push (research/m9livegl1a-photonshader); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1b-exposureintent.yml` | Build M9Cam M9LIVEGL1B Exposure Intent | pull_request; push (research/m9livegl1b-exposureintent); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1c-appearanceparity.yml` | Build M9Cam M9LIVEGL1C Appearance Parity | pull_request; push (research/m9livegl1c-appearanceparity); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1d-illuminantcolor.yml` | Build M9Cam M9LIVEGL1D Illuminant Color | pull_request; push (research/m9livegl1d-illuminantcolor); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1e-colorisolate.yml` | Build M9Cam M9LIVEGL1E Color Isolate | pull_request; push (research/m9livegl1e-colorisolate); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1f-tonelut1a.yml` | Build M9Cam M9LIVEGL1F Tone LUT | pull_request; push (research/m9livegl1f-tonelut1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1p-livepairdiag1a.yml` | Build M9Cam M9LIVEGL1P Live Pair Diagnostics | pull_request; push (research/m9livegl1p-livepairdiag1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1q-paircurve1a.yml` | Build M9Cam M9LIVEGL1Q Pair Curve | pull_request; push (research/m9livegl1q-paircurve1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1r-exposureauthorityfix1.yml` | Build M9Cam M9LIVEGL1R FIX1 Exposure Authority | pull_request; push (research/m9livegl1r-exposureauthorityfix1); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1r-exposuredomain1a.yml` | Build M9Cam M9LIVEGL1R Exposure Domain | pull_request; push (research/m9livegl1r-exposuredomain1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1s-previewsurfacelock1a.yml` | Build M9Cam M9LIVEGL1S Preview Surface Lock | pull_request; push (research/m9livegl1s-previewsurfacelock1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1t-continuouspreview1a.yml` | Build M9Cam M9LIVEGL1T Continuous Preview | pull_request; push (research/m9livegl1t-continuouspreview1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1u-sidecartransport1a.yml` | Build M9Cam M9LIVEGL1U Sidecar Transport | pull_request; push (research/m9livegl1u-sidecartransport1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1v.yml` | Build M9Cam M9LIVEGL1V | push (research/m9livegl1v-spatialgate1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl1w.yml` | Build M9Cam M9LIVEGL1W | push (research/m9livegl1w-atomicstate1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl2a.yml` | Build M9Cam M9LIVEGL2A | push (research/m9livegl2a-controlledoes); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl2b.yml` | Build M9Cam M9LIVEGL2B | push (research/m9livegl2b-focuscontinuity); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl2c.yml` | Build M9Cam M9LIVEGL2C | push (research/m9livegl2c-inverseprecision); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl2d.yml` | Build M9Cam M9LIVEGL2D | push (research/m9livegl2d-autoplacement); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl2e.yml` | Build M9Cam M9LIVEGL2E | push (research/m9livegl2e-previewevidence); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl2f.yml` | Build M9Cam M9LIVEGL2F | push (research/m9livegl2f-curvecontract); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livegl2g.yml` | Build M9Cam M9LIVEGL2G | push (research/m9livegl2g-exposureenergy); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livepreview1a-fullrender720p.yml` | Build M9Cam M9LIVEPREVIEW1A Full Render 720p | push (research/m9livepreview1a-fullrender720p); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livepreview1b-fullrender1080p-main.yml` | Build M9Cam M9LIVEPREVIEW1B Full Render 1080p Main | push (research/m9livepreview1b-fullrender1080p-main); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livewysiwyg1a-currentexposure.yml` | Build M9Cam LIVEWYSIWYG1A Current Exposure | pull_request; push (research/m9livewysiwyg1a-currentexposure); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livewysiwyg1b-displayedcapturelock.yml` | Build M9Cam LIVEWYSIWYG1B Displayed Capture Lock | pull_request; push (research/m9livewysiwyg1b-displayedcapturelock); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livewysiwyg1c-fullsource.yml` | Build M9Cam LIVEWYSIWYG1C Full Source Final Boundary | pull_request; push (research/m9livewysiwyg1c-fullsource); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livewysiwyg1e-fullsource-throttle.yml` | Build M9Cam LIVEWYSIWYG1E Full Source Throttle | pull_request; push (research/m9livewysiwyg1e-fullsource-throttle); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livewysiwyg1f-liveorientation.yml` | Build M9Cam LIVEWYSIWYG1F Live Orientation | pull_request; push (research/m9livewysiwyg1f-liveorientation); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9livewysiwyg1g-normalpriority.yml` | Build M9Cam LIVEWYSIWYG1G Normal Priority | pull_request; push (research/m9livewysiwyg1g-normalpriority); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9nativehsm1a-sat2standard1a.yml` | Build M9Cam M9NATIVEHSM1A SAT2STANDARD1A | push (research/m9nativehsm1a-sat2standard1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9nativehsm1a-sat2standard1b-nativefix.yml` | Build M9Cam M9NATIVEHSM1A SAT2STANDARD1B NATIVEFIX | push (research/m9nativehsm1a-sat2standard1b-nativefix); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9noisecancel1a-quietchroma.yml` | Build M9Cam M9NOISECANCEL1A QUIETCHROMA | push (research/m9-noisecancel1a-quietchroma); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9noisecancel1b-decoupled.yml` | Build M9Cam M9NOISECANCEL1B DECOUPLED | push (research/m9-noisecancel1b-decoupled); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9noiseperf1a-parallel8.yml` | Build M9Cam M9NOISEPERF1A PARALLEL8 | push (research/m9-noiseperf1a-parallel8); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9phasenoiseperf1a-banded.yml` | Build M9Cam M9PHASENOISEPERF1A BANDED EXACT | push (research/m9-phasenoiseperf1a-banded); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9phasenoiseperf1b-symtile.yml` | Build M9Cam M9PHASENOISEPERF1B SYMTILE EXACT | push (research/m9-phasenoiseperf1b-symtile); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9phasenoiseperf1c-adaptive128.yml` | Build M9Cam M9PHASENOISEPERF1C ADAPTIVE128 EXACT | push (research/m9-phasenoiseperf1c-adaptive128); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9prepperf1a-parallel8.yml` | Build M9Cam M9PREPPERF1A PARALLEL8 | push (research/m9-prepperf1a-parallel8); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9prepperf1b-persistent8.yml` | Build M9Cam M9PREPPERF1B PERSISTENT8 EXACT | push (research/m9-prepperf1b-persistent8); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9previewheap1a.yml` | Build M9Cam M9PREVIEWHEAP1A | push (research/m9-previewheap1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9previewstability1a.yml` | Build M9Cam M9PREVIEWSTABILITY1A | push (research/m9-previewstability1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9previewtc20neg1a.yml` | Build M9Cam M9PREVIEWTC20NEG1A | push (research/m9-previewtc20neg1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9previewtc20neutral1a.yml` | Build M9Cam M9PREVIEWTC20NEUTRAL1A | push (research/m9-previewtc20neutral1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9primaryexport1a.yml` | Build M9Cam M9PRIMARYEXPORT1A | push (research/m9-primaryexport1a-priority); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9primaryexport1b-freshfirst.yml` | Build M9Cam M9PRIMARYEXPORT1B FRESHFIRST | push (research/m9-primaryexport1b-freshfirst); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9rbrollback1a.yml` | Build M9Cam M9RBROLLBACK1A | pull_request; workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9rootcause1a.yml` | Build M9Cam M9ROOTCAUSE1A | pull_request; workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9sensorport1a-anyraw-fallofftgt1a.yml` | Build M9Cam M9SENSORPORT1A Any RAW + FALLOFFTGT1A | push (research/m9sensorport1a-anyraw-fallofftgt1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9sensortarget1a.yml` | Build M9Cam M9SENSORTARGET1A | push (research/m9sensortarget1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9shutterdrawlock1a.yml` | Build M9Cam M9SHUTTERDRAWLOCK1A | push (research/m9-shutterdrawlock1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9shuttertrace1a.yml` | Build M9Cam M9SHUTTERTRACE1A | pull_request; push (research/m9-shuttertrace1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9shuttertrace1b.yml` | Build M9Cam M9SHUTTERTRACE1B | push (research/m9-shuttertrace1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9spoolreset1a.yml` | Build M9Cam M9SPOOLRESET1A CLEANBACKLOG | push (research/m9-spoolreset1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9spoolstream1a.yml` | Build M9Cam M9SPOOLSTREAM1A | push (research/m9-spoolstream1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9tapmeter1a.yml` | Build M9Cam 2.04 TAPMETER1A | push (research/m9-tapmeter1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9tg2neutral1a.yml` | Build M9Cam M9TG2NEUTRAL1A | pull_request; workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9tg2still1a.yml` | Build M9Cam M9TG2STILL1A | pull_request; workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9toneauth1a-sameraw-abc.yml` | Build M9Cam M9TONEAUTH1A SAME-RAW ABC | push (research/m9toneauth1a-sameraw-abc); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9toneauth1b-sameraw-abc-runtimefix.yml` | Build M9Cam M9TONEAUTH1B SAME-RAW ABC RUNTIMEFIX | push (research/m9toneauth1b-sameraw-abc-runtimefix); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9tonebound1a-050ev.yml` | Build M9Cam M9TONEBOUND1A 050EV | push (research/m9tonebound1a-050ev); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9toneforensics1a-sat2nativefix.yml` | Build M9Cam M9TONEFORENSICS1A SAT2 NATIVEFIX | push (research/m9toneforensics1a-sat2nativefix); workflow_dispatch | 2026-10-04 |
| `build-m9cam-m9ttl1a-sidecar.yml` | Build M9Cam M9TTL1A Sidecar | push (research/m9ttl1a-sidecar); workflow_dispatch | 2026-10-04 |
| `build-m9cam-metercleanup360.yml` | M9Cam 3.60 METERCLEANUP build, parity, tests and installer | workflow_dispatch | 2026-11-29 |
| `build-m9cam-metermemory353.yml` | M9Cam 3.53 METERMEMORY build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-metertiming356.yml` | M9Cam 3.56 METERTIMING build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-monoaeref1a.yml` | M9Cam 2.83 exact-frame AE reference | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-monoaeref1b.yml` | M9Cam 2.84 optional AE-state handling | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-monodiag1a.yml` | M9Cam 2.68 Mono diagnostic repair | pull_request; workflow_dispatch | 2026-10-09 |
| `build-m9cam-monodiag2a.yml` | M9Cam 2.69 Mono diagnostic delivery | pull_request; workflow_dispatch | 2026-10-09 |
| `build-m9cam-monodiagexport1c.yml` | M9Cam 2.81 Monochrom rejection evidence | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-monodiagview1d.yml` | M9Cam 2.82 copyable rejection report | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-monoplanwait1a.yml` | M9Cam 2.76 Monochrom exposure readiness | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-monoplanwait1b.yml` | M9Cam 2.80 Monochrom exposure readiness | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-monorawgain1a.yml` | M9Cam 2.70 Mono RAW gain budget | pull_request; workflow_dispatch | 2026-10-09 |
| `build-m9cam-monosavepipe1a.yml` | M9Cam 2.79 Monochrom save pipeline | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-monotiming358.yml` | M9Cam 3.58 MONOTIMING build, parity, tests and installer | workflow_dispatch | 2026-11-29 |
| `build-m9cam-nohdr-nativeab.yml` | Build M9Cam NOHDR1A SOURCECAL2A FIXEDGAIN1A NATIVEAB1A JSONSAFE1A | push (m9nohdr1a-sourcecal2a-cmfix-fixedgain1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-noiseguard1a.yml` | M9Cam 2.91 noise input validation | pull_request; workflow_dispatch | 2026-10-16 |
| `build-m9cam-numericcleanup1a.yml` | M9Cam 2.92 explicit numeric conversions | pull_request; workflow_dispatch | 2026-10-16 |
| `build-m9cam-outputmenu1a.yml` | Build M9Cam 2.23 OUTPUTMENU1A | push (research/m9-outputmenu1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-perf2s.yml` | Build M9Cam 2.11 PERF2S | push (research/m9-perf2s-auditopt1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-performance345.yml` | M9Cam 3.45 Performance build, parity, tests and installer | push (codex/m9cam-3.45-performance); workflow_dispatch | 2026-11-26 |
| `build-m9cam-phasenoiseperf1d.yml` | M9Cam 2.96 dynamic phase-noise tiles | pull_request; workflow_dispatch | 2026-10-16 |
| `build-m9cam-photonboundary2q.yml` | Build M9Cam 2.08 PHOTONBOUNDARY2Q RAW handoff diagnostic | push (research/m9-photonboundary2q); workflow_dispatch | 2026-10-04 |
| `build-m9cam-qualitygate1a-sourceaudit.yml` | M9 QUALITYGATE1A source audit | push (research/m9-qualitygate1a-stageaudit); workflow_dispatch | 2026-10-04 |
| `build-m9cam-qualitygate1b.yml` | Build M9Cam 2.06 QUALITYGATE1B SAT diagnostic | push (research/m9-qualitygate1b-satdiag); workflow_dispatch | 2026-10-04 |
| `build-m9cam-quickhold355.yml` | M9Cam 3.55 QUICKHOLD build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-rawgeometry1a.yml` | M9Cam 2.89 RAW geometry validation | pull_request; workflow_dispatch | 2026-10-15 |
| `build-m9cam-rawreadout1a.yml` | Build M9Cam 2.21 RAWREADOUT1A | push (research/m9-rawreadout1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-rawsize1a.yml` | M9Cam 2.87 guarded vendor RAW-size compatibility | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-saturationmenu1a.yml` | Build M9Cam 2.22 SATURATIONMENU1A | push (research/m9-saturationmenu1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-savemode1a.yml` | Build M9Cam 2.24 SAVEMODE1A | push (research/m9-savemode1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-settingsstatus1a.yml` | Build M9Cam 2.25 SETTINGSSTATUS1A | push (research/m9-settingsstatus1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-settlemeter352.yml` | M9Cam 3.52 SETTLEMETER build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-sharpness-closuretest1a.yml` | Build M9Cam SHARPNESS CLOSURETEST1A | push (research/sharpness-closuretest1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sharpness-closuretest1b.yml` | Build M9Cam SHARPNESS CLOSURETEST1B MODE4 | push (research/sharpness-closuretest1b-standard-mode4); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sharpness-sharpsource1b-id1.yml` | Build M9Cam SHARPSOURCE1B ID1 | push (research/sharpness-sharpsource1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sharpness-sharpsource1b.yml` | Build M9Cam SHARPSOURCE1B | push (research/sharpness-sharpsource1b); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sharpness-sharpsource1c-rbanchor1a.yml` | Build M9Cam SHARPSOURCE1C RBANCHOR1A | push (research/sharpness-sharpsource1c-rbanchor1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sharpness-splitdemosaic1a.yml` | Build M9Cam SHARPNESS SPLITDEMOSAIC1A | push (research/sharpness-splitdemosaic1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sharpness-standard-fulliso1a.yml` | Build M9Cam STANDARD FULLISO1A | push (research/sharpness-standard-fulliso1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sourceadapter-rescue1a.yml` | Build M9Cam SOURCEADAPTER RESCUE1A | push (research/sourceadapter-rescue1a-targethsm-perf1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sourceboundaryprobe1a-multisensor.yml` | Build M9Cam SOURCEBOUNDARYPROBE1A MULTISENSOR | push (research/sourceboundaryprobe1a-multisensor); workflow_dispatch | 2026-10-04 |
| `build-m9cam-sourceshading1a-portable.yml` | Build M9Cam SOURCESHADING1A PORTABLE | push (research/sourceadapter-shading1a-portable); workflow_dispatch | 2026-10-04 |
| `build-m9cam-steadysettle354.yml` | M9Cam 3.54 STEADYSETTLE build, parity, tests and installer | workflow_dispatch | 2026-11-28 |
| `build-m9cam-targetdirect1a.yml` | Build M9Cam TARGETDIRECT1A | push (research/targetdirect1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-targetdomaintrace1a.yml` | Build M9Cam TARGETDOMAINTRACE1A | push (research/targetdomaintrace1a); workflow_dispatch | 2026-10-04 |
| `build-m9cam-tracerewind1a.yml` | M9Cam 2.71 pre-shutter trace history | pull_request; workflow_dispatch | 2026-10-10 |
| `build-m9cam-trackingdefault1a.yml` | M9Cam 3.13 AF-C Tap-to-Track Defaults | push (codex/m9-trackingdefault1a-v3.13); workflow_dispatch | 2026-10-27 |
| `build-m9cam-trackingrecovery1a.yml` | M9Cam 3.14 Identity Recovery | push (codex/m9-trackingrecovery1a-v3.14); workflow_dispatch | 2026-11-21 |
| `build-m9cam-uisettings1a.yml` | M9Cam 2.77 settings popup retirement | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-upstream2r-fix1.yml` | Build M9Cam 2.10 UPSTREAM2R FIX1 | push (research/m9-upstream2r-fix1); workflow_dispatch | 2026-10-04 |
| `build-m9cam-upstream2r.yml` | Build M9Cam 2.09 UPSTREAM2R comparison | push (research/m9-upstream2r); workflow_dispatch | 2026-10-04 |
| `build-m9cam-upstreamui1a.yml` | M9Cam 2.85 selected upstream gallery and preview updates | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-upstreamui1b.yml` | M9Cam 2.86 upstream slider and white-theme refinements | pull_request; workflow_dispatch | 2026-10-11 |
| `build-m9cam-wheelpill364.yml` | M9Cam 3.64 WHEELPILL build, parity, tests and installer | workflow_dispatch | 2026-11-29 |
| `build-m9cam-zoomhold362.yml` | M9Cam 3.62 ZOOMHOLD build, parity, tests and installer | workflow_dispatch | 2026-11-29 |
| `build-m9cam-zoomwheel363.yml` | M9Cam 3.63 ZOOMWHEEL build, parity, tests and installer | workflow_dispatch | 2026-11-29 |

## Sharpness research

| File | Name | Triggers | Last changed |
| --- | --- | --- | --- |
| `m9-sharpness-autoiso-resolution.yml` | M9 Sharpness Auto ISO Resolution | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-autoiso-writer-closure.yml` | M9 Sharpness Auto ISO Writer Closure | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-base-lut-provenance.yml` | M9 Sharpness Base LUT Provenance | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-bf561-dataflow.yml` | M9 Sharpness BF561 Dataflow | push (research/sharpness-splitdemosaic1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-binutils-forensics.yml` | M9 Sharpness GNU Blackfin Forensics | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-bit12-contrast-closure.yml` | M9 Sharpness Bit12 Contrast Closure | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-blackfin-forensics.yml` | M9 Sharpness Blackfin Forensics | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-completeness-audit.yml` | M9 Sharpness Completeness Audit | push (research/sharpness-splitdemosaic1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-contrast-dataflow-closure.yml` | M9 Sharpness Contrast Dataflow Closure | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-contrast-placement.yml` | M9 Sharpness Contrast Placement | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-controller-state-consumer.yml` | M9 Sharpness Controller State Consumer Trace | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-descriptor-lut-closure.yml` | M9 Sharpness Descriptor LUT Closure | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-domain-scale.yml` | M9 Sharpness Domain Scale Audit | push (research/sharpness-splitdemosaic1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-gateb-callback-disasm.yml` | M9 Sharpness Gate-B Callback Disassembly | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-gateb-control-trace.yml` | M9 Sharpness Gate-B Control Trace | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-gateb-forensics.yml` | M9 Sharpness Gate B Forensics | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-gateb-setter-disasm.yml` | M9 Sharpness Gate-B Setter Disassembly | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-iso-enum-table-closure.yml` | M9 Sharpness ISO Enum Table Closure | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-iso-menu-pointer-fast.yml` | M9 Sharpness ISO Menu Pointer Fast | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-iso-slot-mapping.yml` | M9 Sharpness ISO Slot Mapping | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-iso-table-fast.yml` | M9 Sharpness ISO Table Fast Decode | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-iso160-noise-closure.yml` | M9 Sharpness ISO160 Noise Closure | push (research/sharpness-rbclosure1a-forensics); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-iso160-noise-fieldmap.yml` | M9 Sharpness ISO160 Noise Field Map | push (research/sharpness-rbclosure1a-forensics); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-l3-archive-extract.yml` | M9 Sharpness L3 Archive Extract | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-lut-archive-functions.yml` | M9 Sharpness LUT Archive Functions | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-luts-proof.yml` | M9 Sharpness LUTS Metadata Proof | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-noise2-sharp-handoff.yml` | M9 Sharpness Noise2 Sharp Handoff | push (research/sharpness-rbclosure1a-forensics); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-off-mask-fast.yml` | M9 Sharpness Off Mask Fast Proof | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-off-mask-source.yml` | M9 Sharpness Off Process Mask Source | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-off-semantics.yml` | M9 Sharpness Off Semantics Proof | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-processinglist-helper-closure.yml` | M9 Sharpness Processing List Helper Closure | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-processinglist-rules.yml` | M9 Sharpness Processing List Rules Inventory | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-processinglist-runtime.yml` | M9 Sharpness Processing List Runtime | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-rbclosure1a-forensics.yml` | M9 Sharpness RBCLOSURE1A Forensics | push (research/sharpness-rbclosure1a-forensics); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-rbclosure1b-fieldxref.yml` | M9 Sharpness RBCLOSURE1B Field Xref | push (research/sharpness-rbclosure1a-forensics); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-rbclosure1b-symbolmap.yml` | M9 Sharpness RBCLOSURE1B Symbol Map | push (research/sharpness-rbclosure1a-forensics); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-rbclosure1c-consumertrace.yml` | M9 Sharpness RBCLOSURE1C Consumer Trace | push (research/sharpness-rbclosure1a-forensics); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-record-builder-closure.yml` | M9 Sharpness Record Builder Closure | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-record-format-strings.yml` | M9 Sharpness Record Format Strings | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-recordclass-off-closure.yml` | M9 Sharpness Record Class Off Closure | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-reference-selftest.yml` | M9 Sharpness Reference Selftest | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-reference-vectors.yml` | M9 Sharpness Reference Vectors | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-selector4-metadata.yml` | M9 Sharpness Selector4 Metadata Proof | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-selector4-pointer-writer.yml` | M9 Sharpness Selector4 Pointer Writer Trace | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-setprocess-kernel-ref.yml` | M9 Sharpness SetProcess Kernel Reference | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-splitdemosaic-parity.yml` | M9 Sharpness Split Demosaic Parity | push (research/sharpness-splitdemosaic1a); workflow_dispatch | 2026-10-04 |
| `m9-sharpness-stage-symbol-map.yml` | M9 Sharpness Stage Symbol Map | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |

## Research

| File | Name | Triggers | Last changed |
| --- | --- | --- | --- |
| `edgeplacement-research.yml` | Verify M9EDGEPLACEMENT1A Research | push (**); workflow_dispatch | 2026-10-04 |
| `m9-bf547-full-disasm-export.yml` | M9 BF547 Full Disassembly Export | push (research/sharpnessforensics1a); workflow_dispatch | 2026-10-04 |
| `m9-bodyqual1a-source-snapshot.yml` | M9 BODYQUAL1A source snapshot | push (research/m9-bodyqual1a-subjectheadroom1a); workflow_dispatch | 2026-10-04 |
| `m9-tapmeter1a-source.yml` | M9 TAPMETER1A source audit | push (research/m9-tapmeter1a); workflow_dispatch | 2026-10-04 |
| `research-m9detail1i-green-guide.yml` | Research M9DETAIL1I green guide | pull_request; push (research/m9detail1a-offline); workflow_dispatch | 2026-10-04 |
| `research-m9detail1j-native-fallback.yml` | Research M9DETAIL1J native clip fallback | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1l-bounded-direction.yml` | Research M9DETAIL1L bounded directional carrier | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1m-sharp-chroma.yml` | Research M9DETAIL1M sharp-chroma boundary | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1n-coherent-sharp.yml` | Research M9DETAIL1N coherent Sharp | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1o-common-mode.yml` | Research M9DETAIL1O common-mode censor | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1p-wb-noise2.yml` | Research M9DETAIL1P WB Noise2 chain | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1q-censor-recon.yml` | Research M9DETAIL1Q censor reconstruction | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1r-ratio-censor.yml` | Research M9DETAIL1R ratio censor reconstruction | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1s-green-raw.yml` | Research M9DETAIL1S green RAW reconstruction | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1t-clipped-direction.yml` | Research M9DETAIL1T clipped directional carrier | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1u-sign-safe.yml` | Research M9DETAIL1U sign-safe carrier | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1v-chroma-consensus.yml` | Research M9DETAIL1V chroma-consensus gate | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1w-nosharp-factorial.yml` | Research M9DETAIL1W no-Sharp green/interpolation factorial | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1x-interp-consensus.yml` | Research M9DETAIL1X no-Sharp interpolation consensus | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail1y-uncensored-consensus.yml` | Research M9DETAIL1Y uncensored-anchor consensus | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail2a-directional-carrier.yml` | Research M9DETAIL2A no-Sharp directional carrier | pull_request; workflow_dispatch | 2026-10-04 |
| `research-m9detail2b-co-interp.yml` | Research M9DETAIL2B no-Sharp Co interpolation factorial | pull_request; workflow_dispatch | 2026-10-04 |

## Probe / inspection

| File | Name | Triggers | Last changed |
| --- | --- | --- | --- |
| `audit-m9cam-animaleye-ap10k.yml` | M9Cam AP10K animal-eye model provenance | pull_request; workflow_dispatch | 2026-10-26 |
| `debug-m9ttl1a-anchor.yml` | Debug M9TTL1A Anchor | push (research/m9ttl1a-sidecar); workflow_dispatch | 2026-10-04 |
| `inspect-m9-calibration.yml` | Inspect exact RAW sidecar and calibration reporting seam | push (codex/focuscontrol1a-areas-subject-afstate); workflow_dispatch | 2026-10-26 |
| `inspect-m9-focuscontrol1a.yml` | Inspect public M9 3.03 focus and sensor API seams | push (codex/focuscontrol1a-areas-subject-afstate); workflow_dispatch | 2026-10-26 |
| `inspect-m9-focuscontrol2.yml` | Inspect focused Camera2 area and AF-state APIs | push (codex/focuscontrol1a-areas-subject-afstate); workflow_dispatch | 2026-10-26 |
| `inspect-m9cam-basishsm1o-assembled-for-1p.yml` | Inspect M9Cam BASISHSM1O assembled source for 1P | push (m9nohdr1a-sourcecal2a-basishsm1p-nativesource1a); workflow_dispatch | 2026-10-04 |
| `inspect-m9cam-cfaauthority1a-dng-source.yml` | Inspect M9Cam CFAAUTHORITY1A DNG source | push (research/cfaauthority1a-ultrawide1b); workflow_dispatch | 2026-10-04 |
| `probe-m9-308-settings.yml` | Inspect 3.07 Tracking Settings Integration | push (codex/m9-aftracking4a-v3.08); workflow_dispatch | 2026-10-26 |
| `probe-m9-aftracking2a-source.yml` | Inspect inherited M9 tracker test fixture | push (codex/m9-aftracking2a-v3.05); workflow_dispatch | 2026-10-26 |
| `probe-m9-aftracking3a-source.yml` | Inspect M9 3.05 tracking sources for 3.06 | push (codex/m9-aftracking3a-v3.06); workflow_dispatch | 2026-10-26 |
| `probe-m9-autoeye1a.yml` | M9 3.10 Auto Eye Source Audit | push (codex/m9-autoeye1a-v3.10); workflow_dispatch | 2026-10-26 |

## Other

| File | Name | Triggers | Last changed |
| --- | --- | --- | --- |
| `build-m9cam.yml` | Build M9Cam NATIVEPROSPECTIVE1A-SOURCEADAPTER | workflow_dispatch | 2026-10-04 |
| `deliver-m9cam-2-81.yml` | Downloadable signed M9Cam 2.81 installer | pull_request; workflow_dispatch | 2026-10-11 |
| `dispatch-targetinputadapter1a-xiaomi17u.yml` | Dispatch M9Cam TARGETINPUTADAPTER1A Physical Source | push (research/targetinputadapter1a-xiaomi17u-setuptrace1a); workflow_dispatch | 2026-10-04 |
| `focusanimal-model-audit.yml` | FOCUSANIMAL1A independent model provenance audit | pull_request; workflow_dispatch | 2026-10-26 |
| `test-m9-colorperf1a-persistentblocks.yml` | Test M9 COLORPERF1A persistent blocks | push (research/m9-colorperf1a-persistentblocks); workflow_dispatch | 2026-10-04 |
| `test-m9detail1i-guide.yml` | M9DETAIL1I Green Guide Research | pull_request; workflow_dispatch | 2026-10-04 |
| `test-m9detail1o-guard.yml` | M9DETAIL1O WB Guard Research | pull_request; workflow_dispatch | 2026-10-04 |
