"""Separate profile-building and scoring lights for the stability experiment."""
import numpy as np
from scale_inputs import common,extended
from scale_native import project,planck
from stable_native import fit,daylight_offset,allowed
from blue_inputs import sample,literal,lights
from scale_challenge import extra_lights
from native_cal import unit


def sources(root,data):
    nm,xyz = data[:2]
    standard = literal(root/'light.py','DATA_ILLUMINANTS_CIE')
    def take(names):
        return np.stack([sample(standard[k]) for k in names.split()])
    days = take('D50 D55 D60 D65 D75')
    bb = planck(nm,np.array([2400.,2600.,2800.,3000.,3450.,3650.]))
    led = take('LED-B2 LED-B4')
    fl = take('FL4 FL11')
    train = np.vstack([bb,days,led,fl])
    groups = dict(mixed=train,continuous=np.vstack([bb,days]),
                  fluorescent=np.vstack([take('FL1 FL2 FL3 FL4 FL5 FL6 FL7 FL8 FL9 FL10 FL11 FL12'),bb[:3],days[-3:]]),
                  led=np.vstack([take('LED-B1 LED-B2 LED-B3 LED-B4 LED-B5 LED-BH1 LED-V1 LED-V2 LED-RGB1'),bb[:3],days[-3:]]))
    test = list(extra_lights(root))+[(group,z) for _,group,z in lights(root,xyz)]
    assert len(test)==43
    a = np.vstack(list(groups.values())+[data[2][:2]])
    z = np.stack([v for _,v in test])
    assert np.min(np.linalg.norm((a/a.sum(1,keepdims=True))[:,None]-z/z.sum(1,keepdims=True),axis=2))>1e-6
    return groups,test


def known(model,observed,z):
    # Two independently identified reference lights. These measurements are
    # unavailable to the unlabelled candidate. Recover the full diagonal.
    expected = np.mean([np.log(unit(z@s)) for s in model.lamp.curves],axis=0)
    return np.exp(np.median(np.log(unit(observed))-expected,axis=0))


def coefficients(model,data,s,z,d,bias=None):
    n = unit(z@s)*d
    if bias is not None:
        n = n*bias
    k,g,inside = project(*model.spectral,n)
    k,r = k[inside],np.log(g[inside])
    groups = np.arange(len(k))
    return fit(k,r,groups,daylight_offset(model,data[2][0])),allowed(k,groups)


def trials(model,data,s,groups):
    for label,d in [('clean',np.ones(3)),('common',np.array([.8,1.,.8])),
                    ('tilted',np.array([.74,1.,.86]))]:
        anchor = data[2][:2]
        measured = known(model,(anchor@s)*d,anchor)
        coef,ready = coefficients(model,data,s,groups['mixed'],d)
        yield label,d,coef,measured,ready
