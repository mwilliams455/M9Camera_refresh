"""Limit reference colours to the sRGB cube in profile connection space. No image output."""
from field_measure import readjpeg,Path,np,hue,norm
from simulate import table
import sys

M=np.array([[.43606567,.38514709,.14306641],[.2224884,.71687317,.06060791],[.01391602,.09707642,.71409607]])
N=M/M.sum(1,keepdims=True)


def srgb_cube(lab):
    L,a,b=lab.transpose(2,0,1)
    v=(L+16)/116
    q=np.stack([v+a/500,v,v-b/200],axis=-1)
    xyz=np.where(q>6/29,q**3,(q-4/29)*3*(6/29)**2)
    lin=xyz@np.linalg.inv(N).T
    in_range=np.clip(lin,0,1)@N.T
    x,y,z=np.where(in_range>(6/29)**3,np.cbrt(in_range),in_range*(29/6)**2/3+4/29).transpose(2,0,1)
    return np.stack([116*y-16,500*(x-y),200*(y-z)],-1),((lin< -1.e-6)|(lin>1.000001)).any(axis=-1)


def bins(z):
    # Broad blue sample in the upper half of each photo. Bins span four L* units.
    y=z[:256,19:365].reshape(-1,3)
    h=hue(y[:,1:])
    y=y[(y[:,2]<-7)&(h>=205)&(h<295)]
    return [norm(y[(y[:,0]>=lo)&(y[:,0]<lo+4),1:]) for lo in range(16,88,4)]


def trial(folder):
    basefiles=sorted(folder.glob('*.dng'))
    stocks=sorted(p for p in folder.glob('*.jpg') if '_M9_' not in p.name)
    for i,(base,f) in enumerate(zip(basefiles[10:],stocks,strict=True),11):
        ref=readjpeg(f)
        x=ref['lab']
        clip,mask=srgb_cube(x)
        alt=readjpeg(folder/(base.stem+'_C_WB_NoChart.jpg'))['lab']
        own,illegal=srgb_cube(alt)
        assert not illegal.any() and np.max(abs(own-alt))<.0001
        def q(z):
            return np.percentile(norm(z[15:404,19:365,1:]),90)
        diffs = [np.median(a)-np.median(b) for a,b in zip(bins(clip),bins(alt))
                 if min(len(a),len(b))>=100]
        yield dict(id=i,profile=ref['profile'],outside=100*mask[15:404,19:365].mean(),
                   original=q(x),limited=q(clip),noChart=q(alt),bins=len(diffs),
                   blueGap=np.median(diffs) if diffs else '')


if __name__=='__main__':
    table(Path(sys.argv[2])/'field_gamut.csv',list(trial(Path(sys.argv[1]))),'--write' in sys.argv)
