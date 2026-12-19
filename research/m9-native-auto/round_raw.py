"""Test chroma and the historical chart term together on held-out phone RAW tiles."""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
from common_test import inputs
from private_replay import read
from simulate import table,DATA
from split_return import load_renderer
from round_look import compile_look
from start_phone import phone,sampled
from start_raw import capture,grid,coordinates,block_mask,superpixels,pairs
from start_white import choose,projections,curve,decide
from round_render import Standard


def whites(cm,n,raw,bv,blocked,region):
    lookup = curve(cm)
    for mask in ('withheld','full'):
        scene = raw.copy()
        if mask=='withheld':
            scene[blocked] = 0.
        s = choose(cm,n,scene)['broad']
        for label,method,z in [('direct','direct',n),('nearest','nearest',s),
                               ('sourceOnly','direct',s),('projectionOnly','nearest',n)]:
            if mask=='full' and label.endswith('Only'):
                continue
            p,w,_ = projections(cm,z,lookup,False)[method]
            yield mask,label,decide(scene,bv,p,w)[1]
    if sampled(region) is not None:
        yield 'control','patch',sampled(region)


def score(core,output,shape):
    lab = core.lab(core.S[output.reshape(shape)].mean((1,2))@core.M.T)
    s = core.stat(lab)
    return np.array([s['L'],s['a'],s['b'],s['hue']])


def test(args):
    core = load_renderer(args.archive,args.firmware)
    std = Standard(core,args.replay)
    sys.path.append(str(args.skin_archive.resolve()))
    meta = inputs(args.archive)
    masks = np.load(args.skin_archive/'evidence'/'masks.npz',allow_pickle=False)
    records = read(args.archive/'inputs'/'captures.csv')
    files = {}
    sources = list(zip(records,phone(args.archive),strict=True))
    needed = {r['sha'] for r,(_,_,_,_,region) in sources if region}
    for source in args.raw:
        for path in ([source] if source.is_file() else source.glob('*.[dD][nN][gG]')):
            digest = sha256(path.read_bytes()).hexdigest()
            if digest in needed:
                files[digest] = path
    assert len(needed)==16 and needed==set(files)
    look = compile_look()
    acc = defaultdict(list)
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
        for mask,method,f in whites(cm,n,raw,bv,blocked,region):
            matrices = core.matrix(f,*meta)[0]
            for area,pixels in tiles.items():
                for ev in ((-1,0,1) if area.endswith('Skin') else (0,)):
                    by = defaultdict(list)
                    for key in ('sensor','noChart'):
                        linear = pixels.reshape(-1,3)/f@matrices[key].T*2.**ev
                        rgb,output,uv = std.pack(linear)
                        assert np.array_equal(look(rgb,0),output)
                        for stage,value in [('rgb',rgb),('firmware',output),
                                            ('nearestInteger',pairs(core,rgb,'roundBoth'))]:
                            by[stage].append(score(core,value,pixels.shape))
                        if method=='nearest' and mask=='withheld':
                            for name,num in [('gold35',1),('gold7',2)]:
                                by[name].append(score(core,look(rgb,num),pixels.shape))
                        by['packed'].append(uv.mean(axis=0))
                    for stage,(on,off) in by.items():
                        acc[area,mask,method,ev,stage].append((on,off))
    yield 'rawcheck',dict(**std.counts(),cppRGBdiff=0)
    for (area,mask,method,ev,stage),items in sorted(acc.items()):
        a = np.array(items)
        row = dict(area=area,mask=mask,white=method,ev=ev,stage=stage,n=len(a))
        fields = ['cb','cr'] if stage=='packed' else ['L','a','b','hue']
        for j,label in enumerate(fields):
            left,right = a[:,:,j].T
            d = right-left
            if label=='hue':
                d = core.wrap(d)
            for suffix,num in [('On',left.mean()),('Off',right.mean()),('Step',d.mean()),
                               ('Min',d.min()),('Max',d.max())]:
                row[label+suffix] = '' if label=='hue' and not area.endswith('Skin') else num
        yield ('chroma' if stage=='packed' else 'raw'),row


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    cli = argparse.ArgumentParser(description=__doc__)
    for option in ('replay','archive','firmware','skin-archive'):
        cli.add_argument('--'+option,type=Path,required=True)
    cli.add_argument('--raw',nargs='+',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    groups = defaultdict(list)
    for name,record in test(args):
        groups[name].append(record)
    for name,rows in groups.items():
        table((args.write or DATA)/('round_'+name+'.csv'),rows,args.write is not None)
