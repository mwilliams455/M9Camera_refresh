"""Controlled pair generator. Standard LED spectra stand in for a phone emitter."""
import numpy as np
from blue_inputs import sample,literal
from native_cal import unit
from flash_native import isolate,known_white,combine,recover
from method import td0,mat

LEDS = ('LED-B1','LED-B2','LED-B3','LED-B4','LED-B5','LED-BH1','LED-V1','LED-V2','LED-RGB1')
TILT = np.array([.74,1.,.86])


def lamps(root):
    values = literal(root/'light.py','DATA_ILLUMINANTS_CIE')
    return {k:sample(values[k]) for k in LEDS+('A','D50','D55','D65','FL4','FL11')}


def neutral(s,z,d):
    return unit(z@s)*d


def readings(s,d,ambient,emitter,seed,g=.11,h=.19,ratio=1.,material=None,
             change=1.,noise=1.,move=0.,gradient=0.,cast=None):
    """Two locked, linear frames. g and h are green levels under each light alone."""
    rng = np.random.default_rng(55100+seed)
    shade = rng.uniform(.65,1.25,(96,1))
    spot = rng.uniform(.65,1.25,(96,1))
    x = np.ones_like(ambient) if material is None else material
    bg = g*((ambient*x)@s)*d/(ambient@s)[1]
    add = h*((emitter*x)@s)*d/(emitter@s)[1]
    off = shade*bg
    during = shade*bg*ratio*change
    if move:
        n = int(move*len(during))
        during[:n] *= [1.32,.8,.65]
    if cast is not None:
        during *= cast
    on = during+add*shade*spot
    on *= 1.+gradient*np.linspace(-1.,1.,len(on))[:,None]*np.array([1.,0.,-1.])
    def adc(z):
        y = z+noise*rng.normal(size=z.shape)*np.sqrt(1e-8+z*7e-7)
        return np.rint(np.clip(y,0,1)*4095.)/4095.
    return adc(off),adc(on)


def fixed_profiles(model,s,d,bank,data):
    # Only the calibration step sees the flash pair. Distinct lamps from
    # the 43 evaluations, including an independently characterised D55 control.
    flash = bank['LED-B4']
    pairs = [isolate(*readings(s,d,bank[name],flash,i)) for i,name in enumerate(('A','D50'))]
    known = combine(pairs,known_white(model,flash))
    assumed = combine(pairs,known_white(model,bank['D65']))
    xyz = flash@data[1]
    colour = combine(pairs,mat(model.cm,td0(xyz)[0])@xyz)
    direct = neutral(s,bank['D55'],d)
    daylight = recover(direct,known_white(model,bank['D55']))
    assert all(q is not None for q in (known,assumed,colour,daylight))
    return dict(off=np.ones(3),ideal=d,flashSpectrum=known,flashXYZ=colour,
                assumeD65=assumed,knownD55=daylight)
