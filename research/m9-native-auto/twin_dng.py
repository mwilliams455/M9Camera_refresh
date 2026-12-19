"""Read first-IFD Bayer data for this private study. Never read an embedded JPEG as RAW."""
from pathlib import Path
import struct
from hashlib import sha256
import numpy as np
from scipy.ndimage import map_coordinates
from native_cal import bind


def header(f):
    # Narrow reader for trusted study files. The preview may be in a later IFD.
    fields = {}
    types = {1:'B',2:'s',3:'H',4:'I',5:'II',7:'B',9:'i',10:'ii'}
    with f.open('rb') as stream:
        def fetch(offset,size):
            stream.seek(offset)
            return stream.read(size)
        assert fetch(0,4)==b'II*\0'
        addr = struct.unpack('<I',fetch(4,4))[0]
        count = struct.unpack('<H',fetch(addr,2))[0]
        for i in range(count):
            tag,t,n,ptr = struct.unpack('<HHII',fetch(addr+2+12*i,12))
            if tag not in (256,257,258,259,262,273,279,306,33422,50714,50717,50721,50722,
                           50723,50724,50727,50728,50778,50779,51009):
                continue
            size = struct.calcsize('<'+types[t])*n
            raw = fetch(ptr,size) if size>4 else struct.pack('<I',ptr)[:size]
            if t in (2,7):
                val = raw
            else:
                val = np.frombuffer(raw,dtype='<'+types[t][0])
                if t in (5,10):
                    val = val[::2]/val[1::2].astype(float)
                if n==1:
                    val = val[0].item()
            fields[tag] = val
    return fields


def signature(d):
    return bind([d[50778],d[50779]],np.stack([d[50721],d[50722]]).reshape(2,3,3),
                np.stack([d[50723],d[50724]]).reshape(2,3,3),d.get(50727))


def grid(f,d,shade=True):
    w,h = d[256],d[257]
    assert (d[258],d[259],d[262])==(16,1,32803) and d[279]==w*h*2
    assert sorted(d[33422])==[0,1,1,2]
    assert h%32==0 and w%32==0
    # Replicate the previous 600-block sampling at both stored resolutions.
    raw = np.memmap(f,dtype='<u2',mode='r',offset=int(d[273]),shape=(h,w))
    y,x = np.mgrid[0:h:h//192,0:w:w//256].reshape(2,-1)
    assert len(x)==192*256 and not np.any((x|y)%2)
    idx = (y*20//h)*30+x*30//w
    maps = {}
    assert len(d[51009])==3908
    for i in range(4):
        hdr = np.frombuffer(d[51009],'>u4',14,offset=4+976*i)
        assert hdr[0]==9 and tuple(hdr[10:])==(2,2,13,17)
        maps[tuple(hdr[4:6])] = np.frombuffer(d[51009],'>f4',221,offset=96+976*i).astype(float).reshape(13,17)
    values=[]
    for i,b in enumerate(d[50714]):
        dy,dx = divmod(i,2)
        gain = map_coordinates(maps[dy,dx],[(y+1)*12/h,(x+1)*16/w],order=1) if shade else 1.
        z = raw[y+dy,x+dx].astype(float)
        z = gain*(np.minimum(z,d[50717])-b)/(d[50717]-max(d[50714]))
        values.append(np.bincount(idx,weights=z)/np.bincount(idx))
    return np.stack([np.mean(np.array(values)[d[33422]==i],axis=0) for i in range(3)],axis=1)


def raw_digest(p,d):
    with p.open('rb') as f:
        f.seek(d[273])
        return sha256(f.read(d[279])).digest()


def files(roots,forbidden=()):
    seen = set()
    for root in roots:
        for p in sorted(root.rglob('*.dng')):
            d = header(p)
            digest = raw_digest(p,d)
            assert digest not in forbidden
            if digest in seen:
                continue
            seen.add(digest)
            yield p,d,signature(d)
