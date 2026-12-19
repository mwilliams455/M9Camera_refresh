"""Native-only hypotheses about daylight. No camera names or evaluation lights."""
import numpy as np
from blue_native import estimate
from native_cal import unit

AXES = np.stack([np.cos(np.arange(8)*np.pi/8),np.sin(np.arange(8)*np.pi/8)])


def stats(tiles):
    """All rows of a batch must contain the same number of eligible RAW blocks."""
    rgb = np.asarray(tiles,float)
    if rgb.ndim!=3 or rgb.shape[2]!=3 or rgb.shape[1]<60:
        raise ValueError('Insufficient RGB samples')
    q = np.log(unit(rgb)[...,[0,2]])
    # Centre before estimating the mode. A global channel rescaling now only
    # translates the final white. No phone neutral or surface mask is used.
    mid = np.median(q,axis=1,keepdims=True)
    x = q-mid
    cell = np.clip(np.rint(x/.06),-19,19).astype(int)+19
    key = (cell[:,:,0]*39+cell[:,:,1])+np.arange(len(q))[:,None]*1521
    counts = np.bincount(key.ravel(),minlength=len(q)*1521).reshape(len(q),-1)
    idx = counts.argmax(1)
    peak = (np.stack([idx//39,idx%39],axis=1)-19)*.06
    # Clipped histogram edges can represent distant colours. Anchor any
    # edge winner to a real sample and test support in the original coordinates.
    edge = abs(peak).max(1)>=1.139
    if edge.any():
        hit = (key%1521==idx[:,None]).argmax(1)
        peak[edge] = x[np.flatnonzero(edge),hit[edge]]
    near = abs(x-peak[:,None]).max(2)<=.05
    assert (near.sum(1)>0).all()
    white = np.sum(q*near[:,:,None],axis=1)/near.sum(1)[:,None]
    # Order statistics of projected log colours, relative to this dense cluster.
    centred = q-white[:,None]
    a = centred@AXES
    j = np.rint((a.shape[1]-1)*np.array([.03,.10,.25,.50,.75,.90,.97])).astype(int)
    shape = np.partition(a,j,axis=1)[:,j].reshape(len(q),-1)
    width = np.sqrt((centred**2).sum(2).mean(1))
    support = near.mean(1)
    return white,np.column_stack([shape,support,width]),support,width


def neutral(x):
    return np.exp(np.column_stack([x[:,0],np.zeros(len(x)),x[:,1]]))


def synth(s,z,materials,d,rng):
    """Shape exposure varies independently of surface identity. No WB or JPEG."""
    response = z[:,:,None]*s
    x = materials@(response/response[:,:,1:2].sum(1,keepdims=True))
    x = x*d[:,None]*rng.uniform(.22,.58,(*x.shape[:2],1))
    # Common exposure per scene to keep the brightest site below clipping.
    x *= np.minimum(1.,.86/x.max((1,2),keepdims=True))
    return np.maximum(x+rng.normal(size=x.shape)*np.sqrt(1e-8+np.maximum(x,0)*2e-7),1e-5)


def predict_inputs(white,shape):
    return dict(white=white,shape=shape,joint=np.hstack([white,shape]))


class Lights:
    def __init__(self,cm,data,days,leds):
        nm,xyz,lights = data[:3]
        self.curves = np.stack([estimate(cm,xyz,lights[:2],nm,p) for p in (.15,.60)])
        self.days,self.leds = days,leds
        self.refs = [self.expected(grid) for grid in (days,leds)]

    def expected(self,z):
        return np.mean([np.log(unit(z@s))[:,[0,2]] for s in self.curves],axis=0)


class Detector(Lights):
    def __init__(self,cm,data,days,leds,materials,z,y):
        from sklearn.ensemble import ExtraTreesClassifier,ExtraTreesRegressor
        super().__init__(cm,data,days,leds)
        rng = np.random.default_rng(22619)
        d = neutral(rng.uniform(-.36,.36,(len(z),2)))
        features = []
        for start in range(0,len(z),200):
            sl = slice(start,start+200)
            sensors = self.curves[rng.integers(0,2,len(z[sl]))]
            features.append(stats(synth(sensors,z[sl],materials[sl],d[sl],rng)))
        white,shape,_,_ = map(np.vstack,zip(*[(a,b,c[:,None],v[:,None]) for a,b,c,v in features]))
        self.cls = {}
        # Daylight-only expected white. This second step must work even if the
        # family is correctly identified. Restrict its training to daylight.
        self.reg = {}
        expected = self.expected(z[y])
        for key,x in predict_inputs(white,shape).items():
            p = dict(n_estimators=48,min_samples_leaf=6,random_state=23121,n_jobs=1)
            self.cls[key] = ExtraTreesClassifier(**p).fit(x,y)
            if key!='white':
                self.reg[key] = ExtraTreesRegressor(max_features=.65,**p).fit(x[y],expected)

    def infer(self,raw):
        return self.apply(*stats(raw))

    def apply(self,white,shape,support,width):
        features = predict_inputs(white,shape)
        p = {k:m.predict_proba(features[k])[:,1] for k,m in self.cls.items()}
        dist = [np.linalg.norm(white[:,None]-a,axis=2).min(1) for a in self.refs]
        p['nearest'] = (dist[0]<dist[1]).astype(float)
        d = {k:neutral(white-m.predict(features[k])) for k,m in self.reg.items()}
        return p,d,(support>=.2)&(width>=.06),neutral(white)
