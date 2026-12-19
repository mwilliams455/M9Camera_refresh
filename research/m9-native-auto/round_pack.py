"""Audit the two M9 1.216 colour loops and compare every RGB8 pair sum with native C++."""
import argparse
import ctypes as ct
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np
from simulate import DATA,table


def load_replay(root):
    """Load the private host replay built from the supplied, already unpacked image."""
    old = Path.cwd()
    root = root.resolve()
    sys.path.insert(0,str(root/'firm'))
    os.chdir(root)
    try:
        import runfw as fw
    finally:
        sys.path.pop(0)
        os.chdir(old)
    assert fw.sha(fw.fw)=='4f962bb7799ad9a6745ab36c2a3ba59757bfcbd205f50472ddf1b904a5756d20'
    assert fw.sha(fw.bf0)=='61334b081aade232d5900bc43b95b35611502825344f3b30d20713bcb50c8dcb'
    copies = sorted((a,n) for s,a,n in fw.syms if s=='Process_FPGA_YCrCb')
    assert copies==[(0xff6032d0,896),(0xffa03090,896)]
    a,b = [fw.region(fw.blk,p,n) for p,n in copies]
    assert [j for j,(u,v) in enumerate(zip(a,b)) if u!=v]==[880,882,883]
    assert fw.sha(a[:880])=='e7d95989f39f94a0981b53407d6e2b3e13be7580a50470c011b0382f84b31652'
    assert fw.sha(a[:742])=='ee7756d887ac4b49bf62a4dd577ad4a649c70f0b9a97a709277ef81fea9374f2'
    def dis(p,n):
        code = fw.region(fw.blk,p,n)
        return subprocess.check_output([str(root/'firm/tools/bfdis'),hex(p)],input=code).decode()
    for (p,n),caller,alt in zip(copies,[0xff610000,0xffa10320],[0xfeb18000,0xfeb111c8]):
        assert f'{caller+0x800:x} CALL {p:#x}' in dis(caller,3518)
        body = dis(p,n)
        assert f'{p+880:x} CALL {alt:#x}' in body
        for off in (0x12c,0x176,0x1fa,0x23c):
            assert f'{p+off:x} R0 >>>= 0xe' in body
        for off,reg in [(0x11e,1),(0x1ec,7)]:
            assert f'{p+off:x} R{reg} += 0x1' in body
    return fw


def source():
    path = Path(__file__).resolve().parents[2]/'payload/app/src/main/cpp/m9color_jni.cpp'
    assert sha256(path.read_bytes()).hexdigest()=='7945b536f242851db08c492e914344705bc6376cc3e2bb8acde98520fd599777'
    native = '\n'.join(path.read_text().splitlines()[463:476])
    return r"""
#include <cstdint>
extern "C" void prepare(uint8_t* data, int start, int count) {
    for (int i=0; i<count; ++i) {
        int s[3] = {start+i/(512*512),i/512%512,i%512};
        for(int k=0;k<3;k++) {
            int t=s[k]/2;
            data[i*6+k]=t;
            data[i*6+3+k]=s[k]-t;
        }
    }
}
extern "C" void compare(const uint8_t* data, const uint8_t* mcu, int start, int count, int64_t* a) {
    for(int i=0; i<count; ++i) {
        if(start+i/(512*512)>510 || i/512%512>510 || i%512>510) continue;
        const auto rgb0=data+i*6,rgb1=rgb0+3;
        """ + native + r"""
        int x=(i%512)*2,y=i/512;
        const auto block=mcu+(y/8*64+x/16)*256;
        const auto l=block+(x%16)/8*64+(y%8)*8+x%8;
        const auto c=block+128+(y%8)*8+x%16/2;
        int u=c[0]-128,v=c[64]-128;
        int nb=((1-2765*rs)>>1)-((5427*gs)>>1)+4096*bs;
        int nr=4096*rs-3430*gs-666*bs;
        int du=((nb+8192)>>14)-u,dv=((nr+8192)>>14)-v;
        a[0]++;
        a[1]+=(l[0]!=yy0)+(l[1]!=yy1);
        a[2]+=u!=cb;
        a[3]+=v!=cr;
        a[4]+=(u!=cb || v!=cr);
        a[5]+=du!=0;
        a[6]+=dv!=0;
        a[7]+=(du || dv);
        a[8]+=(du<0 || du>1 || dv<0 || dv>1);
        a[9]+=u!=((-2765*rs-5427*gs+8192*bs)>>15);
        a[10]+=u!=((nb-(rs&1))>>14);
        a[11]+=u!=nb/16384;
        a[12]+=v!=nr/16384;
    }
}
"""


def sweep(fw):
    # Padding row and column 511 are never counted. Each sum is realised once.
    r = fw.Replay(1024,1024)
    totals = np.zeros(13,dtype=np.int64)
    with tempfile.TemporaryDirectory() as tmp:
        so = str(Path(tmp)/'native.so')
        subprocess.run(['c++','-std=c++17','-O3','-fPIC','-shared','-x','c++','-','-o',so],
                       check=True,input=source().encode())
        app = ct.CDLL(so)
        app.prepare.argtypes = [ct.c_void_p,ct.c_int,ct.c_int]
        app.compare.argtypes = [ct.c_void_p,ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p]
        app.prepare.restype = app.compare.restype = None
        for start in range(0,511,2):
            count = r.w*r.h//2
            app.prepare(r.dest.ctypes.data,start,count)
            mcu = r.ycc()
            app.compare(r.dest.ctypes.data,mcu.ctypes.data,start,count,totals.ctypes.data)
    assert totals[0]==511**3 and not totals[1:5].any() and not totals[8]
    keys = ('sumTriples yByteDiff cbDiff crDiff eitherDiff nearestCbDiff nearestCrDiff '
            'nearestEitherDiff nearestOutside01 singleShiftCbDiff missingOneCbDiff truncCbDiff truncCrDiff')
    return dict(zip(keys.split(),totals))


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--replay',type=Path,required=True)
    cli.add_argument('--write',type=Path)
    args = cli.parse_args()
    result = sweep(load_replay(args.replay))
    print(result)
    table((args.write or DATA)/'round_packing.csv',[result],args.write is not None)
