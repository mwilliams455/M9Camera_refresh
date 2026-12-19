"""Read verified daylight and lamp spectra. The simulator alone sees the evaluation bank."""
from hashlib import sha1,sha256
import csv
import numpy as np
from native_cal import unit
from method import td0
from stable_inputs import common,extended
from spectral_inputs import SCENE_SKIN,surfaces,load
from flash_inputs import lamps,LEDS
from scale_native import planck

PUBLIC = {
    'IESTM30_15_Sinfo.txt':'30d78f6934c85702a8c8dab52baa1921c105e107',
    'IESTM30_15_Sspds.dat':'f7380843855ca98f7a873e2049275cf33f94873c',
    'IESTM30_15_R99_5nm.dat':'3293c23a3ccf014ee6511786fc4b05615b8d7021',
    'GlassSpecTrans_indoor_illuminants.csv':'cd86ac2e110fda7db4ac655f23189da94c5c8e4c'}
SKY = '9d7867288aacaadcc56e5b0f9753e0f96841025a6186a4e44e36949e321829c2'


def norm(z,xyz):
    return z/(z@xyz[:,1:2])


def library(root,data):
    nm,xyz = data[:2]
    days = np.vstack([extended(root)[:3],data[2][0],extended(root)[3]])
    names = lamps(root)
    leds = np.stack([names[k] for k in LEDS])
    return norm(days,xyz),norm(leds,xyz)


def external(folder,data):
    nm,xyz = data[:2]
    for name,h in PUBLIC.items():
        v = (folder/name).read_bytes()
        assert sha1(f'blob {len(v)}\0'.encode()+v).hexdigest()==h
    files = sorted(folder.glob('*K.csv'))
    assert len(files)==44 and sha256(b''.join(p.read_bytes() for p in files)).hexdigest()==SKY
    daylight = np.stack([np.loadtxt(p,delimiter=',',skiprows=1) for p in files])
    with (folder/'IESTM30_15_Sinfo.txt').open() as f:
        names = list(csv.reader(f))[1:]
    power = np.loadtxt(folder/'IESTM30_15_Sspds.dat',delimiter=',')
    assert [int(x[0]) for x in names]==list(range(1,len(names)+1))
    assert power.shape[1]==len(names)+1
    # Project 1 nm spectra onto linearly interpolated 10 nm responses.
    # Use exactly the same 380 to 740 nm interval for BOTH classes.
    wave = np.arange(380,741)
    assert np.array_equal(wave,power[:361,0]) and np.all(wave==daylight[:,20:381,0])
    weights = np.maximum(1.-abs(wave[:,None]-nm)/10.,0.)
    weights[[0,-1]] *= .5
    def group(prefix):
        use = [int(r[0]) for r in names if r[2].startswith(prefix) and r[3]=='Commercial']
        return norm(power[:361,use].T@weights,xyz)
    bright = norm(daylight[:,20:381,1]@weights,xyz)
    led = group('LED')
    flu = group('Fluorescent')
    assert len(led)==137 and len(flu)==39
    trans = np.loadtxt(folder/'GlassSpecTrans_indoor_illuminants.csv',delimiter=',')
    glass = norm(bright*np.interp(nm,*trans.T),xyz)
    r = np.loadtxt(folder/'IESTM30_15_R99_5nm.dat',delimiter=',')
    assert np.array_equal(nm,r[:77:2,0])
    return bright,led,flu,glass,r[:77:2,1:].T


def match_white(days,leds,s):
    """Use only in the challenge generator. Match the actual sensor, including tint."""
    from scipy.spatial import Delaunay
    response = leds@s
    mesh = Delaunay(unit(response)[:,[0,2]])
    q = unit(days@s)[:,[0,2]]
    simplex = mesh.find_simplex(q)
    ids = np.flatnonzero(simplex>=0)
    cells = simplex[ids]
    transform = mesh.transform[cells]
    w = np.einsum('ijk,ik->ij',transform[:,:2],q[ids]-transform[:,2])
    w = np.column_stack([w,1-w.sum(1)])
    subset = mesh.simplices[cells]
    blend = np.einsum('ij,ijk->ik',w,(leds/response[:,1:2])[subset])
    if len(ids):
        assert w.min()>-1e-10 and abs(unit(blend@s)-unit(days[ids]@s)).max()<1e-10
    return ids,blend


def interpolate(grid,u):
    t = np.asarray(u)
    i = np.minimum(t.astype(int),len(grid)-2)
    return grid[i]+(t-i)[...,None]*(grid[i+1]-grid[i])


def training(root,data,n=2400):
    """Fixed reference lights plus generic, independent reflectance draws."""
    rng = np.random.default_rng(97911)
    nm = data[0]
    days,leds = library(root,data)
    h = n//2
    y = np.arange(n)<h
    z = interpolate(days,rng.uniform(0,4,n))
    a,b = rng.integers(0,len(leds),(2,h))
    t = rng.uniform(0,.5,(h,1))
    t[::2] = 0.
    z[h:] = (1-t)*leds[a]+t*leds[b]
    # No IES spectra in training. The skin subset is disjoint from evaluation.
    kernel = np.exp(-.5*((np.arange(360,761,50)[:,None]-nm)/31.)**2)
    kernel /= kernel.sum(0)
    x = (rng.uniform(.035,.92,(n,144,len(kernel)))@kernel).astype('f4')
    skin = surfaces(root)[SCENE_SKIN]
    for i in range(n):
        count = int(rng.integers(15,79))
        if i%4==1:
            x[i,count:116] = skin[rng.integers(0,len(skin),116-count)]
        if i%4==2:
            x[i] = .13+.74*x[i,rng.integers(0,4,144)]
        if i%4==3:
            x[i,count:] = .05+.82*np.exp(-.5*((nm-rng.uniform(400,700,(144-count,1)))/51.)**2)
        x[i,:count] = rng.uniform(.08,.76,(count,1))+.005*x[i,:count]
    return days,leds,x,z,y


def materials(palette,skin,seed):
    rng = np.random.default_rng(77002+seed)
    # One diverse scene, one portrait, one scene with a dominant object colour,
    # and one grey surface. No material identity is passed to the matcher.
    a = palette[rng.integers(0,len(palette),144)]
    grey = np.broadcast_to(rng.uniform(.1,.7,(144,1)),a.shape)
    varied = a.copy()
    varied[:45] = grey[:45]
    portrait = a.copy()
    portrait[:36] = grey[:36]
    portrait[36:126] = skin[rng.integers(0,len(skin),90)]
    coloured = a.copy()
    coloured[:100] = a[rng.integers(0,144)]
    return dict(varied=varied,portrait=portrait,dominant=coloured,grey=grey)
