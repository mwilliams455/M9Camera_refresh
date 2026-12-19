"""Extra controls using the app's native post-pack rotations, with Tungsten Guard off."""
import ctypes as ct
import hashlib
from pathlib import Path
import subprocess
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def patch(name,digest):
    path = ROOT/'patches'/name/'source.patch'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    text = path.read_text().split('diff --git a/app/src/main/cpp/m9color_jni.cpp')[1]
    return text.split('diff --git ')[0].splitlines()


def additions(rows,first):
    start = next(i for i,s in enumerate(rows) if s.startswith('+'+first))
    stop = next(i for i,s in enumerate(rows[start:],start) if s.startswith(' inline jint packArgb'))
    assert all(s.startswith('+') for s in rows[start:stop])
    return '\n'.join(s[1:] for s in rows[start:stop])


def compile_look():
    source = ROOT/'payload/app/src/main/cpp/m9color_jni.cpp'
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='7945b536f242851db08c492e914344705bc6376cc3e2bb8acde98520fd599777'
    lines = source.read_text().splitlines()
    gold = patch('goldenbrowns418','0e669fce5af34acbcb9abfe1e02ede536ede66251c2200db6e9e17d865e0b4a8')
    orange = patch('oranges423','7aee2fa2103fef8f37a3ccf57c7bd570237130708e57850c6ee7d72bd923fd86')
    half = patch('goldenhalf429','aac42a587e896bc30589e18f255a6690cdd1e394d7d5d7037f5fc347552c3613')
    before,after = [s[1:] for s in half if s.startswith(('+','-')) and 'const double t = ' in s]
    gb = additions(gold,'constexpr double GB418_PI')
    assert gb.count(before)==1 and '7.0 * w' in after
    gb = gb.replace(before,after)
    # Also reproduce the earlier research setting without changing Oranges.
    weaker = gb[gb.index('inline void goldenBrowns418'):].replace('goldenBrowns418','halfTest')
    weaker = weaker.replace('7.0 * w','3.5 * w')
    body = ['#include <cmath>','#include <cstdint>',*lines[43:47],*lines[414:418],gb,weaker,
            additions(orange,'inline void oranges423'),
            'extern "C" void convert(int setting,int n,const uint8_t* p,uint8_t* dst) {',
            'for(int i=0;i<n;++i,p+=6,dst+=6) { const auto rgb0=p,rgb1=p+3;',
            *lines[463:476],
            'double cbModern=cb,crModern=cr;',
            'if(setting==1) halfTest(0.5*(yy0+yy1),cbModern,crModern,cbModern,crModern);',
            'if(setting==2) goldenBrowns418(0.5*(yy0+yy1),cbModern,crModern,cbModern,crModern);',
            'if(setting) oranges423(cbModern,crModern,cbModern,crModern);',
            *lines[478:484],
            'dst[0]=rr0;dst[1]=gg0;dst[2]=bb0;dst[3]=rr1;dst[4]=gg1;dst[5]=bb1;}}']
    with tempfile.TemporaryDirectory() as tmp:
        so = str(Path(tmp)/'look.so')
        subprocess.run(['c++','-std=c++17','-O2','-ffp-contract=off','-fPIC','-shared','-x','c++','-','-o',so],
                       check=True,input='\n'.join(body).encode())
        app = ct.CDLL(so)
    app.convert.argtypes = [ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p]
    app.convert.restype = None
    def run(data,setting):
        assert data.dtype==np.uint8 and data.size%6==0 and data.flags.c_contiguous
        out = np.empty_like(data)
        app.convert(setting,data.size//6,data.ctypes.data,out.ctypes.data)
        return out
    return run
