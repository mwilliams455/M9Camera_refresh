"""Estimate two green-relative basis divisors from a designated neutral.
All readings are linear, co-registered and in a common physical sensor basis.
The emitter reference is a separate input. Never use a flash frame at render time.
"""
import numpy as np
from native_cal import unit


def isolate(off,on,ambient_ratio=1.,valid=None):
    """Subtract the ambient level in the on exposure, then estimate flash white.

    The mask should already exclude clipped photosites in either source. Signal
    levels are relative to saturation. Thresholds are experimental.
    """
    off,on = np.asarray(off,float),np.asarray(on,float)
    if off.shape!=on.shape or off.ndim!=2 or off.shape[1]!=3 or not np.isfinite(ambient_ratio) or ambient_ratio<=0:
        raise ValueError('Invalid exposure or RAW pair')
    signal = on-ambient_ratio*off
    ok = ((off.min(1)>.002)&(off.max(1)<.94)&(on.max(1)<.94)&(signal.min(1)>.012)
          &np.isfinite(signal).all(1))
    if valid is not None:
        ok &= np.broadcast_to(np.asarray(valid,bool),ok.shape)
    if ok.sum()<max(16,.60*len(ok)):
        return None
    l = np.log(unit(signal[ok]))[:,[0,2]]
    mid = np.median(l,axis=0)
    radius = np.percentile(abs(l-mid).max(1),90)
    contrast = np.median(signal[ok,1]/(ambient_ratio*off[ok,1]))
    return dict(white=np.exp([mid[0],0.,mid[1]]),radius=radius,contrast=contrast,
                usable=int(ok.sum()),good=bool(radius<=.035 and contrast>=.5))


def known_white(model,lamp):
    """Two smooth sensitivity reconstructions from the native matrix pair."""
    return np.exp(np.mean([np.log(unit(lamp@s)) for s in model.lamp.curves],axis=0))


def recover(measured,reference):
    """Constant two-channel calibration. A neutral alone cannot supply the reference."""
    if reference is None:
        return None
    return unit(np.asarray(measured))/unit(np.asarray(reference))


def relative(observed,nominal,ref):
    """Estimate ratios to a reference lens. Its own absolute bias remains unknown."""
    q = recover(observed,nominal)
    return q/q[ref]


def combine(pairs,reference):
    """Reject inconsistent repeats. Consistency cannot certify the emitter colour."""
    if reference is None or len(pairs)<2 or any(x is None or not x['good'] for x in pairs):
        return None
    x = np.log(np.array([recover(p['white'],reference) for p in pairs]))
    if np.ptp(x,axis=0).max()>.02:
        return None
    return np.exp(np.median(x,axis=0))
