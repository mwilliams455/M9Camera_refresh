"""Check projected Auto on stored RAWs. Isolate the two lamp terms on the two indoor scenes."""
from pathlib import Path
import json,argparse
import numpy as np
from twin_dng import header,signature,grid
from start_white import choose,curve,projections
from estimator import evaluate,ENGINE,target
from native_cal import unit
from start_raw import superpixels
from common_test import inputs
from split_return import load_renderer
from round_render import Standard
from round_look import compile_look
from field_measure import PATCHES
from simulate import table


def samples(f,d):
    pixels=np.memmap(f,mode='r',dtype='<u2',offset=int(d[273]),shape=(3072,4096))
    gain=np.stack([np.frombuffer(d[51009],'>f4',count=221,offset=96+i*976)
                   .reshape(13,17) for i in range(4)],-1).astype(float)
    return (d,pixels,gain)


def patch(data,coords):
    # Convert portrait boxes back to unrotated RGGB. Keep only interior pairs.
    x0,y0,x1,y1=np.array(coords)*3072/780
    stride=32
    y,x=np.mgrid[int(np.ceil((3072-x1)/2)*2):int(3072-x0)-31:stride,
                 int(np.ceil(y0/2)*2):int(y1)-31:stride]
    return superpixels(data,np.stack([y.ravel(),x.ravel()])).reshape(-1,3)


def lab(rgb):
    # Matrix and TRC in the app's sRGB profile. Evaluate median per small block.
    M=np.array([[.43606567,.38514709,.14306641],[.2224884,.71687317,.06060791],[.01391602,.09707642,.71409607]])
    x=rgb.astype(float)/255
    lin=np.where(x<.04045,x/12.92,((x+.055)/1.055)**2.4)
    v=lin.reshape(-1,16,16,3).reshape(-1,4,4,4,4,3).mean((2,4)).reshape(-1,3)
    xyz=(v@M.T)/M.sum(1)
    a,b,c=np.where(xyz>(6/29)**3,np.cbrt(xyz),xyz*(29/6)**2/3+4/29).T
    return np.median(np.stack([116*b-16,500*(a-b),200*(b-c)]),1)


def check(args):
    meta=inputs(args.archive)
    core=load_renderer(args.archive,args.firmware)
    std=Standard(core,args.replay)
    look=compile_look()
    raw,patches,tests=[],[],[]
    for i,f in enumerate(sorted(args.folder.glob('*.dng')),1):
        r=json.loads((args.folder/(f.stem+'_M9_PRIMARY.json')).read_bytes())['renderer']
        c=r['m9Compare466']
        n=np.array(c['phoneRGB'])
        a,b=[np.array([c[k+'_neutral'+ch] for ch in 'RGB']) for k in 'AB']
        d=header(f)
        cm=signature(d)
        assert np.max(abs(d[50728]-a))<1.e-6
        assert np.allclose(cm,meta[0]['calibratedCM'][::-1],rtol=0,atol=1.e-10)
        assert r['toneBound1A']['tc20Retired412'] and r['effectiveRenderGainAfterRepresentationScale']==1
        assert r['targetFalloff1A']['strengthPercent']==33
        x=grid(f,d)
        s=choose(cm,n,x)['broad']
        path=curve(cm)
        bv=c['bv256']
        def wb(z,u):
            v,q,k=projections(cm,u,path,False)['nearest']
            pre,end,labels=evaluate(z@v.T,bv)
            return pre,end,unit(np.linalg.solve(v,target(*end))),labels,k
        pre,end,res,labels,k=wb(x,s)
        diff=100*np.max(abs(res/b-1))
        raw.append(dict(id=i,startMax=abs(s-c['startRGB']).max(),maxPosition=abs(np.array(pre)-c['preLimit']).max(),
                        validDiff=int((labels>=0).sum())-c['validBlocks'],maxFinalPct=diff,
                        limit=int(pre!=end),kelvinDiff=k-c['kelvin'],before=core.matrix(a,*meta)[2],after=core.matrix(b,*meta)[2]))
        weights=r['m9SceneWhite426']['weights']
        if i>2:
            assert weights['lamp']==0
            continue
        assert weights['m9']==0 and weights['lamp']>0
        lamp=r['m9LampWhite419']
        lp=np.array(lamp['estimate'])
        kr,kb=lamp['keepRatioRB']
        def bare(power):
            return n**(1-weights['lamp'])*(lp/np.array([kr,1.,kb])**power)**weights['lamp']
        assert np.max(abs(a-bare(1)))<1.e-6
        if i==1:
            y,xpos=np.mgrid[:30,:20]
            box=np.rot90((xpos>=5)&(xpos<16)&(y>=10)&(y<23),1).ravel()
            masks={'all':np.zeros(600,bool),'omitToyBox':box}
            masks.update({'omitZone'+str(j):labels==j for j in (1,3,6)})
            for name,mask in masks.items():
                q=x.copy()
                q[mask]=0
                pos,clamp,neutral,_,_=wb(q,s)
                tests.append(dict(case=name,omitted=int(mask.sum()),x=pos[0],y=pos[1],
                                  red=neutral[0],blue=neutral[2],gainRB=100*((res[0]/neutral[0])/(res[2]/neutral[2])-1),
                                  count1=ENGINE.statistics['count'][1],count6=ENGINE.statistics['count'][6],
                                  weight1=ENGINE.statistics['weight'][1],weight6=ENGINE.statistics['weight'][6]))
        data=samples(f,d)
        variants=dict(A=a,B=b,C=b,phone=n,start=s,omit=bare(0),half=bare(.5))
        for name,coords in PATCHES[i].items():
            p=patch(data,coords)
            assert len(p)
            row=dict(id=i,patch=name,n=len(p))
            for variant,q in variants.items():
                m=core.matrix(q,*meta)[0]['bare' if variant=='C' else 'current']
                linear=(p/q)@m.T
                rgb,baseline,_=std.pack(linear)
                assert np.array_equal(look(rgb,0),baseline)
                val=lab(look(rgb,2))
                row.update({variant+col:v for col,v in zip(('L','a','b'),val)})
            patches.append(row)
    assert len(raw)==18
    return dict(replay=raw,samples=patches,influence=tests,packing=[std.counts()])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('folder','out','archive','firmware','replay'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    for k,v in check(a).items():table(a.out/('field_'+k+'.csv'),v,a.write)
