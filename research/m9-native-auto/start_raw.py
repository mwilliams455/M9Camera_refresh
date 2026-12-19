"""Recreate the eight archived RAW grids and withhold all measurement areas."""
import argparse
from pathlib import Path
import sys
import hashlib
from collections import defaultdict
import numpy as np
from common_test import inputs
from guard import gap
from private_replay import read
from simulate import DATA,table
from split_return import load_renderer
from start_phone import phone,sampled
from start_white import choose,curve,projections,decide


def capture(path):
    from originals import parse
    d = parse(path)
    assert (d[256],d[257],d[259])==(4096,3072,1)
    assert np.array_equal(d[33422],[0,1,1,2])
    pixels = np.memmap(path,dtype='<u2',mode='r',offset=int(d[273]),shape=(3072,4096))
    shading = np.stack([np.frombuffer(d[51009],'>f4',count=221,offset=96+i*976)
                        .reshape(13,17) for i in range(4)],-1).astype(float)
    return d,pixels,shading


def grid(data):
    from scipy.ndimage import map_coordinates
    d,pixels,shading = data
    y,x = np.mgrid[0:3072:16,0:4096:16].reshape(2,-1)
    idx = (y*20//3072)*30+x*30//4096
    values = []
    for i,black in enumerate(d[50714]):
        gain = map_coordinates(shading[:,:,i],[(y+1)*12/3072,(x+1)*16/4096],order=1)
        a = pixels[y+i//2,x+i%2].astype(float)
        signal = gain*(np.minimum(a,d[50717])-black)/(d[50717]-max(d[50714]))
        values.append(np.bincount(idx,weights=signal)/np.bincount(idx))
    return np.stack([values[0],(values[1]+values[2])*.5,values[3]],axis=1)


def coordinates(masks,key,kind):
    if kind=='light':
        return np.indices((5,5)).reshape(2,25)*32+np.array([[1172],[2064]])
    mask = np.zeros((128,96),bool)
    y,x = masks[key+'_'+kind].T
    mask[y,x] = True
    return np.array(np.where(np.rot90(mask)))*32


def block_mask(top,height=32):
    # Reject whole blocks touched by any pixel of any measuring tile.
    blocked = np.zeros((20,30),bool)
    for y,x in top.T:
        blocked[y*20//3072:(y+height-1)*20//3072+1,x*30//4096:(x+height-1)*30//4096+1]=True
    return blocked.flatten()


def superpixels(data,coord):
    from scipy.ndimage import map_coordinates
    d,pixels,shading = data
    gain = shading.copy()
    common = np.exp(np.log(gain).mean(2))
    y,x = np.indices(common.shape)
    outer = (x<17*.25)|(x>=17*.75)|(y<13*.25)|(y>=13*.75)
    power = np.clip(.30/max(1e-12,np.median(np.log2(common[outer]))),0,1)
    gain *= common[...,None]**(power-1)
    top,left = coord
    y,x = np.indices((16,16))*2
    values = []
    for i,black in enumerate(d[50714]):
        u,v = y+top[:,None,None]+i//2,x+left[:,None,None]+i%2
        q = map_coordinates(gain[:,:,i],[u*12/3071,v*16/4095],order=1,mode='nearest')
        r = ((v-2047.5)**2+(u-1535.5)**2)/(.25*(4096**2+3072**2))
        fall = np.exp2(-.33*r*(.748884976+r*(-.451344997+.592459977*r)))
        signal = np.clip((pixels[u,v].astype(float)-black)/(d[50717]-black),0,1)
        values.append(np.rint(np.rint(signal*65535)*q/gain.max())*(gain.max()/65535)*fall)
    return np.stack([values[0],(values[1]+values[2])*.5,values[3]],axis=-1)


def pairs(core,rgb,kind):
    # Two neighbouring CFA superpixels, with the project's signed chroma arithmetic.
    if kind=='rgb':
        return rgb
    r,g,b = rgb.reshape(-1,3).astype(np.int64).T
    yy = (4899*r+9617*g+1868*b)>>14
    rs,gs,bs = (x.reshape(-1,2).sum(1) for x in (r,g,b))
    cb = ((-2765*rs+1)>>1)-((5427*gs)>>1)+((8192*bs)>>1)
    cr = ((8192*rs)>>1)-((6860*gs)>>1)-((1332*bs)>>1)
    cb = (cb+(8192 if kind in ('roundCb','roundBoth') else 0))>>14
    cr = (cr+(8192 if kind in ('roundCr','roundBoth') else 0))>>14
    signed = lambda x: np.repeat((x+128)%256-128,2)
    result = core.finish(np.stack((yy,signed(cb),signed(cr)),1),0.,False).reshape(rgb.shape)
    if kind=='flat':
        return core.finish(core.ycc(rgb.reshape(-1,3)),0.,False).reshape(rgb.shape)
    return result


def check_pairs(core,x,f,meta,acc,verify=None):
    for ev in (-1,0,1):
        by = defaultdict(list)
        matrix = core.matrix(f,*meta)[0]
        for method in ('sensor','noChart'):
            src = (x.reshape(-1,3)/f)@matrix[method].T
            fw = core.fw(src*2.**ev).reshape(x.shape)
            # Identical pairs must agree with the reference uniform-sample code.
            sample = fw.reshape(-1,3)[:2048]
            flat = core.finish(core.ycc(sample),0.,False)
            assert np.array_equal(pairs(core,np.repeat(sample,2,axis=0),'pair')[::2],flat)
            for kind in ('rgb','flat','pair','roundCb','roundCr','roundBoth'):
                result = pairs(core,fw,kind)
                if verify and kind=='pair':
                    verify(fw,result)
                lab = core.lab(core.S[result].mean((1,2))@core.M.T)
                by[kind].append(list(core.stat(lab).values())[1:])
        for kind,(on,off) in by.items():
            acc['pairs'][ev,kind].append([*on,*off,off[2]-on[2]])


def replay(core,args):
    import study
    meta = inputs(args.archive)
    masks = np.load(args.skin_archive/'evidence'/'masks.npz',allow_pickle=False)
    records = read(args.archive/'inputs'/'captures.csv')
    needed = {r['sha'] for r in records if r['group'] in ('lamp','card')}
    assert len(needed)==8
    check = None
    if args.cpp:
        from start_cpp import compile_pair
        folder,check,state = compile_pair()
    paths = {}
    for src in args.raw:
        for path in ([src] if src.is_file() else src.glob('*.[dD][nN][gG]')):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in needed:
                paths[digest] = path
    if set(paths)!=needed:
        raise ValueError('Need all seven original lamp files and the original card DNG')
    acc = defaultdict(lambda:defaultdict(list))
    for rec,(cm,n,raw,bv,region) in zip(records,phone(args.archive),strict=True):
        if rec['sha'] not in paths:
            continue
        data = capture(paths[rec['sha']])
        actual = grid(data)
        assert abs(actual-raw).max()<1e-12
        blocked = np.zeros(600,bool)
        patch = sampled(region)
        for area,expected in region.items():
            top = coordinates(masks,rec['key'],'skin' if area=='lampSkin' else area)
            blocked |= block_mask(top)
            pixels = superpixels(data,top)*float(rec['gain'])
            means = pixels.reshape(-1,4,4,4,4,3).mean((2,4)).reshape(expected.shape)
            assert np.allclose(means,expected,atol=1e-9,rtol=1e-7)
            if area=='lampSkin':
                check_pairs(core,pixels,patch,meta,acc,check)
        for label,remove in [('full',np.zeros(600,bool)),('withheld',blocked)]:
            scene = raw.copy()
            scene[remove] = 0.
            for choice,q in choose(cm,n,scene).items():
                if choice not in ('reported','median','broad','diverse'):
                    continue
                states = [('start',q)]
                for method,(p,w,_) in projections(cm,q,curve(cm),False).items():
                    if method in ('direct','nearest','fixedK'):
                        states.append((method,decide(scene,bv,p,w)[1]))
                for stage,f in states:
                    m = core.matrix(f,*meta)[0]['sensor']
                    for name,x in region.items():
                        z = study.score(x/f,m,0.,False,0)
                        acc['withheld'][name,label,choice,stage].append(
                            [remove.sum(),gap(q,n)>1e-7,gap(q,patch),*z[1:]])
    if args.cpp:
        folder.cleanup()
        print('Native pair check',state)
        assert state['differences']==0
    for name,records in acc.items():
        keys = ('ev,method','aOn,bOn,hOn,aOff,bOff,hOff,delta') if name=='pairs' else (
                 'area,mode,choice,stage','excluded,changed,sourceError,a,b,hue')
        for key,rows in sorted(records.items()):
            row = dict(zip(keys[0].split(','),key),n=len(rows))
            row.update(zip(keys[1].split(','),np.mean(rows,axis=0)))
            if name=='withheld' and row['area']!='lampSkin':
                row['hue']=''
            yield name,row


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('archive','firmware','skin-archive'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--raw',type=Path,nargs='+',required=True)
    cli.add_argument('--write',type=Path)
    cli.add_argument('--cpp',action='store_true')
    args = cli.parse_args()
    core = load_renderer(args.archive,args.firmware)
    sys.path.append(str(args.skin_archive.resolve()))
    groups = defaultdict(list)
    for key,row in replay(core,args):
        groups[key].append(row)
    for key,rows in groups.items():
        table((args.write or DATA)/('start_'+key+'.csv'),rows,args.write is not None)
