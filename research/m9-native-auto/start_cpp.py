"""Optional arithmetic comparison with the checked-in native RGB pair path."""
from pathlib import Path
from hashlib import sha256
import subprocess
import tempfile
import numpy as np


def compile_pair():
    path = Path(__file__).resolve().parents[2]/'payload/app/src/main/cpp/m9color_jni.cpp'
    if sha256(path.read_bytes()).hexdigest()!='7945b536f242851db08c492e914344705bc6376cc3e2bb8acde98520fd599777':
        raise ValueError('Use the same C++ source revision for the arithmetic test')
    lines = path.read_text().splitlines()
    parts = ['#include <cstdio>','#include <cstdint>',*lines[43:47],*lines[414:418],
             'int main() { const double tgCbGain=1.,tgCrGain=1.; unsigned char x[6];',
             'while (std::fread(x,1,6,stdin)==6) {auto rgb0=x,rgb1=x+3;',
             *lines[463:484],
             'x[0]=rr0; x[1]=gg0; x[2]=bb0; x[3]=rr1; x[4]=gg1; x[5]=bb1;',
             'if (std::fwrite(x,1,6,stdout)!=6) return 1;} return 0;}']
    folder = tempfile.TemporaryDirectory()
    exe = str(Path(folder.name)/'pair')
    subprocess.run(['c++','-std=c++17','-O2','-ffp-contract=off','-x','c++','-','-o',exe],
                   check=True,input='\n'.join(parts).encode())
    state = {'pairs':0,'differences':0}
    def check(data,predicted):
        assert data.dtype==np.uint8 and data.size%6==0
        actual = subprocess.run([exe],check=True,input=data.tobytes(),stdout=subprocess.PIPE)
        z = np.frombuffer(actual.stdout,dtype='u1').reshape(predicted.shape)
        state['differences']+=int((predicted!=z).sum())
        state['pairs']+=int(data.size//6)
    return folder,check,state
