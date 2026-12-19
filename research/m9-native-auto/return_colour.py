"""Optional check through the archived M9 Standard colour and tone routines."""
from collections import defaultdict
import sys
import numpy as np

from transfer import output_matrix, expanded


class ColourTest:
    def __init__(self,root,firmware):
        sys.path.insert(0,str(root.resolve()))
        import core

        def load(filename):
            with np.load(root/'inputs'/filename,allow_pickle=False) as items:
                return dict(items)

        core.setup(firmware,load('colour.npz'))
        self.core = core
        self.metadata, self.fit = load('metadata.npz'), load('fit.npz')
        self.groups = defaultdict(list)
        self.by_sensor = defaultdict(list)

    def measure(self, bank, model, layout, kind, mats, raw, ideal, flags):
        # One 20% neutral and held colour signals at one-half exposure.
        core = self.core
        linear = np.concatenate([raw @ mats.transpose(0,2,1), ideal[None,:,:]], axis=0)
        linear[:,0,:] *= .4
        for exposure in ((.25,.5,1.) if layout=='balanced' else (.5,)):
            rgb = core.render((linear*exposure).reshape(-1,3),0.,False)
            lab = core.lab8(rgb).reshape(linear.shape)
            distance = np.linalg.norm(lab[:-1,:,1:]-lab[-1,:,1:],axis=-1)
            signal = np.stack([distance[:,0],distance[:,1:].mean(axis=1)],axis=1)
            if layout == 'balanced':
                self.groups[bank,layout,kind,exposure].append(signal)
            if exposure != .5:
                continue
            if layout == 'biased':
                self.groups[bank,layout,kind,exposure].append(signal)
                continue
            self.groups[bank,'all',kind,exposure].append(signal)
            if layout != 'balanced':
                self.groups[bank,'otherLayouts',kind,exposure].append(signal)
            if flags['stable']:
                self.groups[bank,'stable',kind,exposure].append(signal)
            if flags['colour']:
                self.groups[bank,'colour',kind,exposure].append(signal)
            if bank == 'peers':
                self.by_sensor[model,kind].append(signal)

    def __call__(self, bank, model, lamp, layout, variant, kind, mats, raw, ideal, flags, ops, n):
        self.measure(bank,model,layout,kind,mats,raw,ideal,flags)
        if kind == 'native' and bank == 'primary':
            # Use the phone's previous renderer only on the bank carrying its calibration.
            common = self.core.matrix(n,self.metadata,self.fit)[0]['current']
            for label in ('frozen','usual'):
                def lookup(white):
                    if label == 'frozen':
                        return common
                    return self.core.matrix(white,self.metadata,self.fit)[0]['current']
                matrices = expanded(ops, lookup)
                transforms = np.stack([output_matrix(p,lut) for p,lut in matrices.values()])
                self.measure(bank,model,layout,label,transforms,raw,ideal,flags)

    def tables(self, metrics):
        summary, sensors = [], []
        for (bank,layout,kind,exposure), rows in sorted(self.groups.items()):
            for row in metrics(rows):
                summary.append(dict(bank=bank,layout=layout,conversion=kind,exposure=exposure,**row))
        for (model,kind), rows in sorted(self.by_sensor.items()):
            for row in metrics(rows):
                sensors.append(dict(model=model,conversion=kind,**row))
        return [('return_lab.csv',summary),('return_lab_sensors.csv',sensors)]
