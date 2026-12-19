"""Locate the scale discrepancy upstream of the colour rendering. Share aggregates only."""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import brentq
from native_cal import unit,bind
from private_replay import read
from start_phone import phone,sampled
from start_raw import capture,coordinates,grid,superpixels
from scale_native import Scale,direct,project
from scale_inputs import inputs_for_scale
from simulate import DATA,table


def sidecars(paths):
    logs = defaultdict(list)
    for p in paths:
        with ZipFile(p) as z:
            for name in z.namelist():
                if name.endswith('.json'):
                    s = json.loads(z.read(name))
                    if 'captureResult' in s:
                        key = s['dng']
                        logs[key].append(s)
    return logs


def raw_sites(data,coord):
    d,img,shading = data
    y,x = np.indices((16,16))*2
    top,left = coord[:,:,None,None]
    values,gains = [],[]
    for j,b in enumerate(d[50714]):
        u,v = top+y+j//2,left+x+j%2
        values.append((img[u,v].astype(float)-b)*1023/d[50717])
        gains.append(map_coordinates(shading[:,:,j],[u*12/3071,v*16/4095],mode='nearest',order=1))
    return np.stack(values,-1),np.stack(gains,-1)


def mix(x,green=None):
    g = np.mean(x[...,1:3],axis=-1) if green is None else x[...,green]
    return np.stack([x[...,0],g,x[...,3]],axis=-1)


def median(x):
    tiles = x.reshape(-1,4,4,4,4,3).mean((2,4))
    return np.median(tiles.reshape(-1,3),axis=0)


def stats(rows):
    a = np.asarray(rows,float)
    return dict(n=len(a),mean=a.mean(),low=a.min(),high=a.max())


def run(args):
    sys.path.append(str(args.skin_archive.resolve()))
    dat,extra = inputs_for_scale(args.spectra)
    records = read(args.archive/'inputs'/'captures.csv')
    masks = np.load(args.skin_archive/'evidence'/'masks.npz',allow_pickle=False)
    logs = sidecars(args.zips)
    files = {}
    wanted = {r['sha'] for r in records}
    for src in args.raw:
        for f in ([src] if src.is_file() else src.glob('*.[dD][nN][gG]')):
            digest = sha256(f.read_bytes()).hexdigest()
            if digest in wanted:
                files[digest] = f
    assert set(files)==wanted and len(wanted)==20
    acc,cache,counts = defaultdict(list),{},defaultdict(int)
    for rec,(cm,n,r,bv,reg) in zip(records,phone(args.archive),strict=True):
        data = capture(files[rec['sha']])
        d,img,shading = data
        assert np.array_equal(d[50728],n)
        assert d[50717] in (1023.,16368.) and np.all(d[50714]*1023./d[50717]==64)
        assert np.allclose(grid(data),r,rtol=0,atol=1e-12)
        ids = [d[50778],d[50779]]
        colors = np.array([d[50721],d[50722]]).reshape(2,3,3)
        cc = np.array([d[50723],d[50724]]).reshape(2,3,3)
        assert 50727 not in d and np.array_equal(bind(ids,colors,cc),cm)
        if cm.tobytes() not in cache:
            cache[cm.tobytes()] = Scale(cm,dat,extra)
        scale = cache[cm.tobytes()]
        counts['originals'] += 1
        counts['tenBit' if d[50717]==1023 else 'expanded'] += 1
        if rec['file'] in logs:
            # One old filename has two sidecars. Resolve by ISO and time without using white.
            options = logs[rec['file']]
            counts['rejectedLogs'] += len(options)-1
            log, = [x for x in options if x['captureResult']['iso']==d[34855] and
                    abs(x['captureResult']['exposureTimeNs']*1e-9-d[33434])<1e-6]
            assert np.array_equal(log['captureResult']['neutralColorPoint'],n)
            assert np.array_equal(log['raw']['blackLevelPattern'],d[50714])
            assert log['raw']['whiteLevel']==d[50717] and log['raw']['cfa']==0
            assert np.array_equal([log['m9Renderer']['neutral'+j] for j in 'RGB'],n)
            counts['logMatches'] += 1
        z = sampled(reg)
        if z is None:
            continue
        area = 'grey' if 'grey' in reg else 'light'
        coord = coordinates(masks,rec['key'],area)
        sites,gains = raw_sites(data,coord)
        def record(k,v):
            acc[area,k].append(float(v))
        def factor(rgb):
            k,s,valid = project(*scale.spectral,rgb)
            assert valid
            return s
        bayer = median(mix(sites))
        shade = median(mix(sites*gains))
        replay = median(superpixels(data,coord))
        assert abs(unit(replay)-z).max()<1e-7
        # Exposure and the DNG container scale multiply all channels equally.
        assert abs(factor(16*bayer)-factor(bayer))<1e-12
        green = np.median(sites.mean(axis=(1,2)),axis=0)
        record('greenDiffPct',100*abs(green[1]/green[2]-1))
        record('greenSignal',bayer[1])
        record('whiteClip',np.mean(np.any(sites>=959,axis=-1)))
        record('bayer',factor(bayer))
        for i in [1,2]:
            record('green'+str(i),factor(median(mix(sites,i))))
        for db in (-1,1):
            record('black'+str(db),factor(bayer-db))
        # How far must a common black pedestal move to close this gap?
        def zero(db):
            return factor(bayer-db)-1
        lo = -10*bayer.max()
        assert zero(lo)*zero(0.)<=0
        record('requiredBlackShift',brentq(zero,lo,0.))
        record('greenOnlyBlackShift',bayer[1]*(1-factor(bayer)))
        record('shaded',factor(shade))
        record('replay',factor(replay))
        record('reported',factor(n))
        record('direct',project(*scale.native,z)[1])
        for label,mat in [('skipCC',bind(ids,colors)),('twiceCC',bind(ids,colors,cc@cc))]:
            record(label,project(*direct(mat,*dat[:2]),z)[1])
        k,g,interval,e = scale.estimate(z)
        record('mixtureLow',interval[0])
        record('mixtureHigh',interval[1])
        record('guarded',e)
        record('residual',g/e)
    assert counts['logMatches']==16 and len(cache)==1
    yield 'files',[dict(**counts,calibrations=len(cache))]
    yield 'bayer',[dict(area=area,test=k,**stats(rows)) for (area,k),rows in sorted(acc.items())]


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('archive','skin-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--zips',type=Path,nargs='+',required=True)
    cli.add_argument('--raw',type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    for name,data in run(args):
        table((args.write or DATA)/('scale_'+name+'.csv'),data,args.write is not None)
