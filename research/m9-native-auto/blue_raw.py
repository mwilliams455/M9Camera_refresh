"""Replay real paired Bayer samples while freezing white and separating matrix rows."""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
from blue_native import Response,proposals,relative_blue,lock_pair
from start_white import choose
from blue_inputs import common
from common_test import inputs
from private_replay import read
from round_look import compile_look
from round_raw import score,whites
from round_render import Standard
from simulate import DATA,table
from split_return import load_renderer
from start_isolate import contributions
from start_phone import phone
from start_raw import capture,grid,coordinates,block_mask,superpixels


def panels(args):
    sys.path.append(str(args.skin_archive.resolve()))
    masks = np.load(args.skin_archive/'evidence'/'masks.npz',allow_pickle=False)
    records = read(args.archive/'inputs'/'captures.csv')
    sources = list(zip(records,phone(args.archive),strict=True))
    files = {}
    needed = {r['sha'] for r,(_,_,_,_,region) in sources if region}
    for source in args.raw:
        for path in ([source] if source.is_file() else source.glob('*.[dD][nN][gG]')):
            digest = sha256(path.read_bytes()).hexdigest()
            if digest in needed:
                files[digest] = path
    assert len(needed)==16 and needed==set(files)
    for rec,(cm,n,raw,bv,region) in sources:
        if rec['sha'] not in files:
            continue
        data = capture(files[rec['sha']])
        assert abs(grid(data)-raw).max()<1e-12
        tiles = {}
        blocked = np.zeros(600,bool)
        for area,expected in region.items():
            top = coordinates(masks,rec['key'],'skin' if area.endswith('Skin') else area)
            blocked |= block_mask(top)
            pixels = superpixels(data,top)*float(rec['gain'])
            means = pixels.reshape(-1,4,4,4,4,3).mean((2,4)).reshape(expected.shape)
            assert np.allclose(means,expected,atol=1e-9,rtol=1e-7)
            tiles['windowSkin' if rec['group']=='window' else area] = pixels
        selected = {k:f for mask,k,f in whites(cm,n,raw,bv,blocked,region)
                    if (mask=='withheld' and k=='nearest') or k=='patch'}
        hidden = raw.copy()
        hidden[blocked] = 0.
        yield cm,tiles,dict(reported=n,**selected),choose(cm,n,hidden)['broad']


def run(args):
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    meta = inputs(args.archive)
    look = compile_look()
    dat = common(args.spectra)
    cache = {}
    acc,parts = defaultdict(list),defaultdict(list)
    for cm,tiles,states,source in panels(args):
        assert abs(cm-meta[0]['calibratedCM'][::-1]).max()<1e-10
        if cm.tobytes() not in cache:
            cache[cm.tobytes()] = Response(cm,dat),Response(cm,(*dat[:-1],None))
        smooth,plain = cache[cm.tobytes()]
        for white,f in states.items():
            m = core.matrix(f,*meta)[0]
            options = proposals(m['noChart'],m['fit'],m['bare'],smooth.predictions(f),plain.predict(f))
            methods = dict(H=m['sensor'],**{k:options[k] for k in ('off','relative','half','native','rebuilt','absolute','fitBlue')})
            methods['ratioFit'] = smooth.ratio_fit(f,m['noChart'])
            if white=='nearest':
                for suffix,z in [('Source',source),('Reported',states['reported'])]:
                    other = core.matrix(z,*meta)[0]['noChart']
                    estimate = smooth.predict(z)
                    methods['lookup'+suffix] = relative_blue(m['noChart'],estimate)
                    methods['two'+suffix] = lock_pair(m['noChart'],estimate,z,f)
                    methods['native'+suffix] = relative_blue(methods['rebuilt'],estimate)
                    methods['delta'+suffix] = m['noChart']+(relative_blue(other,estimate)-other)
            for area,pixels in tiles.items():
                skin = area.endswith('Skin')
                for ev in ((-1,0,1) if skin and white!='reported' else (0,)):
                    scaled = (pixels.reshape(-1,3)/f)*2.**ev
                    linear = {k:scaled@a.T for k,a in methods.items()}
                    for k in set(linear)-{'H','native','rebuilt','nativeSource','nativeReported'}:
                        assert np.array_equal(linear[k][:,:2],linear['off'][:,:2])
                    off = linear['off']
                    if skin:
                        # The only change from 'off' to 'relative' is in the blue row.
                        row = methods['relative'][2]-methods['off'][2]
                        dr = (scaled[:,0]-scaled[:,1])*row[0]
                        db = (scaled[:,2]-scaled[:,1])*row[2]
                        assert abs(dr+db+off[:,2]-linear['relative'][:,2]).max()<1e-10
                    summary = {}
                    for name,z in linear.items():
                        if ev!=0 and name not in ('H','off','relative','native','ratioFit','lookupSource','lookupReported','twoSource','twoReported','nativeReported'):
                            continue
                        rgb,out,uv = std.pack(z)
                        assert np.array_equal(look(rgb,0),out)
                        lab = score(core,out,pixels.shape)
                        summary[name] = lab
                        pct = 100*(z.mean(0)/off.mean(0)-1)
                        clipped = ((z<0)|(z>1)).any(axis=1).mean()
                        for stage,value in [('standard',lab),('gold7',score(core,look(rgb,2),pixels.shape))]:
                            acc[area,white,ev,stage,name].append([*value,*pct,clipped,*uv.mean(0)])
                    if not skin or ev!=0:
                        continue
                    # Hold the gains fixed and swap H-on rows for H-off in every order.
                    values = []
                    for bits in range(8):
                        if bits in (0,7):
                            values.append(summary['off' if bits else 'H'])
                        else:
                            v = np.where((bits>>np.arange(3))&1,off,linear['H'])
                            values.append(score(core,std.pack(v)[1],pixels.shape))
                    parts[area,white].append([*(contributions(values)[:,3]),values[7][3]-values[0][3],
                                              summary['relative'][3]-values[7][3],
                                              *(100*np.array([dr.mean(),db.mean()])/off[:,2].mean())])
    yield 'rawcheck',dict(**std.counts(),calibrations=len(cache))
    for key,items in sorted(parts.items()):
        entry = dict(area=key[0],white=key[1],n=len(items))
        entry.update(zip('rDegrees gDegrees bDegrees totalDegrees relativeDegrees rgPct bgPct'.split(),
                         np.mean(items,axis=0)))
        yield 'rows',entry
    for key,items in sorted(acc.items()):
        area,white,ev,stage,method = key
        row = dict(area=area,white=white,ev=ev,stage=stage,method=method,n=len(items))
        cols = 'L a b hue redPct greenPct bluePct clip cb cr'.split()
        row.update(zip(cols,np.mean(items,axis=0)))
        if area.endswith('Skin'):
            delta = core.wrap(np.array(items)[:,3]-np.array(acc[area,white,ev,stage,'off'])[:,3])
            row.update(hueStep=delta.mean(),minStep=delta.min(),maxStep=delta.max(),redder=int((delta<0).sum()))
        else:
            row.update(hue='',hueStep='',minStep='',maxStep='',redder='')
        yield 'raw',row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('firmware','archive','replay','skin-archive','spectra'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--raw',type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    results = defaultdict(list)
    for k,row in run(args):
        results[k].append(row)
    for k,group in results.items():
        table((args.write or DATA)/('blue_'+k+'.csv'),group,args.write is not None)
