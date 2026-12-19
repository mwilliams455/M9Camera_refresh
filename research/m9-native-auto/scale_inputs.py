"""Shared lamp assumptions, with fixed light names confined to the modelling stage."""
import numpy as np
from blue_inputs import common,sample,literal


def inputs_for_scale(root):
    data = common(root)
    s = literal(root/'light.py','DATA_ILLUMINANTS_CIE')
    extra = np.stack([sample(s[k]) for k in ('D50','FL2','FL4','FL6','FL8','FL11','LED-RGB1','LED-V1')])
    return data,extra


def extended(root):
    s = literal(root/'light.py','DATA_ILLUMINANTS_CIE')
    family = ['D50','D55','D60','D75']+['FL'+str(i) for i in range(1,13)]
    family += ['LED-B2','LED-B3','LED-B4','LED-BH1','LED-RGB1','LED-V1','LED-V2']
    return np.stack([sample(s[k]) for k in family])
