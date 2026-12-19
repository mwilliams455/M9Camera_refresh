"""One Standard colour and packing path shared by the RAW and spectral tests."""
import numpy as np
from round_pack import load_replay
from start_raw import pairs


class Standard:
    def __init__(self,core,path):
        self.fw = load_replay(path)
        self.core = core
        self.cache = {}
        self.pixels = self.pairs = 0

    def pack(self,linear):
        # Flatten into rows without changing horizontal pairs. Discard padding.
        x = linear.reshape(-1,3)
        n = len(x)
        assert n%2==0 and np.isfinite(x).all()
        h = 8*((n+2047)//2048)
        if h not in self.cache:
            self.cache[h] = self.fw.Replay(256,h)
        r = self.cache[h]
        q = np.clip(np.rint(np.maximum(x,0)*16383),0,16383).astype('u2')
        for plane,channel in zip(r.imgs[:3],q.T):
            plane.ravel()[:n] = channel
            plane.ravel()[n:] = 0
        rgb = r.colour(r.imgs[:3],sat=2,contrast=2).reshape(-1,3)[:n].copy()
        assert np.array_equal(rgb,self.core.fw(x))
        packed = self.fw.unpack(r.ycc()).reshape(-1,3)[:n].astype('i4')-[0,128,128]
        cbcr = packed[::2,1:]
        assert np.array_equal(cbcr,packed[1::2,1:])
        result = self.core.finish(packed,0.,False)
        assert np.array_equal(result,pairs(self.core,rgb,'pair'))
        self.pixels += n
        self.pairs += n//2
        return rgb,result,cbcr

    def flat(self,linear,look=None):
        # Each spectral sample is one pair of identical pixels.
        rgb,out,uv = self.pack(np.repeat(linear.reshape(-1,3),2,axis=0))
        assert np.array_equal(out[::2],out[1::2])
        assert np.array_equal(out[::2],self.core.render(linear.reshape(-1,3),0.,False))
        if look is not None:
            assert np.array_equal(look(rgb,0),out)
            self.alternatives = {}
            for key,k in [('gold35',1),('gold7',2),('nearestInteger',0)]:
                result = look(rgb,k) if k else pairs(self.core,rgb,'roundBoth')
                if k:
                    assert np.array_equal(result[::2],self.core.render(linear.reshape(-1,3),3.5*k,True))
                self.alternatives[key] = self.core.lab8(result[::2]).reshape(linear.shape)[...,1:]
        return (self.core.lab8(out[::2]).reshape(linear.shape)[...,1:],
                uv.reshape(*linear.shape[:-1],2))

    def counts(self):
        return dict(pixels=self.pixels,pairs=self.pairs,standardRGBdiff=0,reconstructedRGBdiff=0)
