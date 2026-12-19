"""Private log and matching DNG replay. Publish grouped diagnostics only."""
import argparse
import json
import sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.ndimage import map_coordinates
from scale_native import Scale,split
from scale_inputs import common,extended
from scale_logs import pair
from native_cal import bind
from chroma_native import Library,normal,distance,nearest,choose,srgb
from method import mat
from simulate import DATA,table


def dng_grid(f,c,a):
    from originals import parse
    d = parse(f)
    w,h = d[256],d[257]
    assert (w,h)==(a['frameWidth'],a['frameHeight'])
    assert d[34855]==a['iso'] and abs(d[33434]-a['exposureTimeSeconds'])<1e-7
    assert (d[258],d[259])==(16,1) and sorted(d[33422])==[0,1,1,2]
    factor = d[50717]/a['whiteLevel']
    assert factor in (1,16) and np.array_equal(d[50714],factor*np.array(a['blackLevel']))
    assert np.max(abs(d[50728]-c['nativeSensorNeutralColorPoint']))<1e-6
    assert np.array_equal([d[50778],d[50779]],pair(c,'nativeReferenceIlluminant'))
    for i,p in [(50721,'nativeColorMatrix'),(50723,'nativeCalibrationTransform'),(50964,'nativeForwardMatrix')]:
        assert np.max(abs(np.stack([d[i],d[i+1]]).reshape(2,3,3)-pair(c,p)))<1e-6
    assert len(d[51009])==3908 and d[279]==2*w*h
    pixels = np.memmap(f,dtype='<u2',mode='r',offset=int(d[273]),shape=(h,w))
    y,x = np.indices((30,40)).reshape(2,-1,1)
    i,j = np.indices((8,8)).reshape(2,1,-1)
    ys = ((y+(i+.5)/8)*h/60).astype(int)*2
    xs = ((x+(j+.5)/8)*w/80).astype(int)*2
    means,shaded = [],[]
    good = np.ones(len(x),bool)
    sites = {}
    for i in range(4):
        header = np.frombuffer(d[51009],'>u4',14,offset=4+i*976)
        assert header[0]==9 and tuple(header[10:])==(2,2,13,17)
        sites[tuple(header[4:6])] = i
    for ch,black in enumerate(d[50714]):
        offset = divmod(ch,2)
        a1,a2 = ys+offset[0],xs+offset[1]
        levels = (pixels[a1,a2].astype(float)-black)/(d[50717]-black)
        gain = np.frombuffer(d[51009],'>f4',221,offset=96+sites[offset]*976).astype(float).reshape(13,17)
        assert np.min(gain)>.5 and np.max(gain)<10
        corr = map_coordinates(gain,[a1*12/(h-1),a2*16/(w-1)],order=1)
        good &= (levels.max(1)<.98)&(levels.mean(1)>.008)
        means.append(levels.mean(1))
        shaded.append((levels*corr).mean(1))
    def rgb(z):
        cfa = np.array(d[33422])
        return np.stack([np.mean(np.array(z)[cfa==i],axis=0) for i in range(3)],axis=1)[good]
    return rgb(shaded),rgb(means),((y[:,0]>=15)*2+(x[:,0]>=20))[good],w


def anchored(c,lib,n,opts):
    # Diagonal CameraCalibration cancels when both source and neutral are
    # divided by it. Refuse the shortcut for a general change of basis.
    cc = pair(c,'nativeCalibrationTransform')
    assert np.max(abs(cc*(1-np.eye(3))))<1e-10
    assert np.array_equal(pair(c,'nativeReferenceIlluminant'),[21,17])
    fm = pair(c,'nativeForwardMatrix')
    assert abs(fm.sum(2)-np.array([.9642,1.,.8249])).max()<.005
    native = normal(srgb(np.array([.9642,1.,.8249]))@mat(fm,lib.locate(n)[0]))
    g,ts,rs,inside = opts
    # Translate the smooth model to the native ForwardMatrix prediction.
    # Keep only the hypothesised differences between lights.
    return native,(g,native+(ts-ts[0]),rs,inside)


def compare(rows):
    k = len(rows)
    n,t = (np.stack([v[i] for v in rows]) for i in (0,1))
    i,j = np.triu_indices(k,1)
    delta = abs(np.log(n[i]/n[j])).max(axis=1)
    gap = distance(t[i],t[j])
    # Differences are diagnostic only. No other capture enters the light choice.
    return dict(pairs=len(gap),sameWhite=int((delta==0).sum()),
                sameWhiteDifferentCCM=int(((delta==0)&(gap>0)).sum()),
                near=int((delta<=.02).sum()),nearMax=gap[delta<=.02].max(initial=0),
                differentWhiteSameCCM=int(((delta>0)&(gap==0)).sum()),
                maxWhiteGapAtSameCCM=delta[gap==0].max(initial=0))


def run(args):
    sys.path.append(str(args.skin_archive.resolve()))
    data = common(args.spectra)
    extra = extended(args.spectra)
    raw = {p.stem:p for root in args.raw for p in root.rglob('*.dng')}
    seen = set()
    groups = defaultdict(list)
    for root in args.logs:
        for path in sorted(root.rglob('*_M9_PRIMARY.json')):
            r = json.loads(path.read_bytes())['renderer']
            c,a = r['sourceCalibrationAudit1A'],r['rawShadingAudit1A']
            name = path.name.removesuffix('_M9_PRIMARY.json')
            assert c['captureResultMatchesRequestedPhysicalCamera']
            assert name==Path(c['dngPath']).stem and name not in seen
            seen.add(name)
            assert a['captureColorCorrectionMode'] in (0,1)
            if a['captureColorCorrectionMode']==0:
                continue
            cm = bind(pair(c,'nativeReferenceIlluminant').tolist(),pair(c,'nativeColorMatrix'),
                      pair(c,'nativeCalibrationTransform'))
            groups[round(c['focalLengthMm'],2),cm.tobytes()].append((cm,name,c,a))
    assert len(seen)==93 and len(groups)==4
    out,pairs = [],[]
    for label,key in zip(['secondary','main','short','long'],sorted(groups)):
        lib = Library(Scale(groups[key][0][0],data,extra),data,extra)
        rows,full = [],[]
        for cm,name,c,a in groups[key]:
            n = np.array(c['nativeSensorNeutralColorPoint'])
            capture = np.array(c['captureColorCorrectionTransform'])
            t = normal(capture)
            opts = lib.options(n)
            g,ts,rs,inside = opts
            i = nearest(t,ts)
            miss = distance(t,ts[i])
            gap = np.max(distance(ts[:,None],ts))
            forward,shift = anchored(c,lib,n,opts)
            ii = nearest(t,shift[1])
            m = nearest(forward,ts)
            residual = distance(t,shift[1][ii])
            rows.append((n,capture,abs(capture.sum(1)-1).max(),g[0],g[i],miss,gap,len(g),inside,
                         residual,distance(t,forward),float(i==m),float(i==ii),g[ii],float(i==0)))
            if name not in raw:
                continue
            rgb,bare,q,w = dng_grid(raw[name],c,a)
            assert len(rgb)>=24
            methods,original,j,width = choose(opts,t,rgb)
            decision,offset,j2,_ = choose(shift,t,rgb)
            assert original==i and ii==offset and j==j2
            noShade = choose(opts,t,bare)[2]
            omit = [choose(opts,t,rgb[q!=k])[2] for k in range(4) if (q==k).any() and (q!=k).sum()>=24]
            full.append([len(rgb),w>4096,g[0],g[i],g[j],width,len(g)>1,
                         i==j,noShade==j,all(p==j for p in omit),methods['both']!=1,
                         methods['contrast']!=1,miss,gap,len(omit),j==m,j==ii,j==0,
                         decision['both']!=1,decision['contrast']!=1])
        fields = np.array([v[2:] for v in rows])
        e,h,u,m,b,p,inrange,em,dm,prior,stable,shifted,bb = fields.T
        out.append(dict(stream=label,n=len(rows),unique=len({v[1].tobytes() for v in rows}),
                    maxRowError=e.max(),meanSmooth=h.mean(),minSmooth=h.min(),maxSmooth=h.max(),
                    meanCCM=u.mean(),low=int((u<.9).sum()),alternatives=int((p>1).sum()),
                    outside=int((1-inrange).sum()),medianMiss=np.median(m),medianSpan=np.median(b),
                    missAboveSpan=int(((p>1)&(m>b)).sum()),medianCCMtoForward=np.median(dm),
                    anchoredMiss=np.median(em),anchoredMean=shifted.mean(),
                    anchoredAboveSpan=int(((p>1)&(em>b)).sum()),sameAsForward=int((prior*(p>1)).sum()),
                    sameAsAnchored=int((stable*(p>1)).sum()),smoothChosen=int((bb*(p>1)).sum()),
                    **compare(rows)))
        if full:
            a = np.array(full)
            row = dict(stream=label,n=len(a),blocks=int(a[:,0].sum()),minBlocks=int(a[:,0].min()),
                       large=int(a[:,1].sum()))
            row.update(zip('smooth ccm raw width'.split(),a[:,2:6].mean(0)))
            row.update(zip('alternatives match shadingStable quadrantStable both contrast'.split(),
                           a[:,6:12].sum(0).astype(int)))
            row.update(zip('forwardMatch anchoredMatch smoothMatch anchoredBoth anchoredContrast'.split(),
                           (a[:,6:7]*a[:,15:]).sum(0).astype(int)))
            pairs.append(dict(**row,meanMiss=a[:,12].mean(),meanSpan=a[:,13].mean(),
                              quadrants=int(a[:,14].sum()),informativeMatch=int((a[:,6]*a[:,7]).sum())))
    assert sum(r['n'] for r in pairs)==10
    for name,batch in [('logs',out),('dng',pairs)]:
        table((args.write or DATA)/('chroma_'+name+'.csv'),batch,args.write is not None)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cmd = argparse.ArgumentParser(description=__doc__)
    for name in ('spectra','skin-archive'):
        cmd.add_argument('--'+name,type=Path,required=True)
    for name in ('logs','raw'):
        cmd.add_argument('--'+name,type=Path,nargs='+',required=True)
    cmd.add_argument('--write',type=Path)
    run(cmd.parse_args())
