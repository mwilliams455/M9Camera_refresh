"""Common reference data and the separate warm and mixed-light validation set."""
import numpy as np
from hashlib import sha256
from spectral_inputs import NM,literal,sample,CHART,DIGEST
from native_cal import unit

BASIS = ('D65','A','LED-B1','LED-B5')


def common(root):
    for name,h in DIGEST.items():
        if sha256((root/name).read_bytes()).hexdigest()!=h:
            raise ValueError('Input revision changed for '+name)
    cmf = literal(root/'observer.py','DATA_CMFS_STANDARD_OBSERVER')['CIE 1931 2 Degree Standard Observer']
    xyz = np.array([cmf[i] for i in NM])
    illuminants = literal(root/'light.py','DATA_ILLUMINANTS_CIE')
    lamps = np.stack([sample(illuminants[l]) for l in BASIS])
    target = np.loadtxt(root/'responsivity.csv',delimiter=',',skiprows=1,usecols=(-3,-2,-1))
    target = target*NM[:,None]
    chart = literal(root/'chart.py','DATA_BABELCOLOR_AVERAGE')
    refs = np.array([sample(v) for v in chart.values()])[np.r_[CHART-1140,0,1]]
    return NM,xyz,lamps,target,refs


def validation(root):
    """Use only the complement of the hash partition used in the earlier study."""
    from openpyxl import load_workbook
    book = load_workbook(root/'skin.xlsx',read_only=True,data_only=True)
    try:
        rows = book.active.iter_rows(values_only=True)
        assert np.array_equal(next(rows)[1:],NM)
        spectra = {}
        for row in rows:
            z = np.asarray(row[1:],dtype='<f8')
            h = sha256(z.tobytes()).digest()
            if h[0]>=64:
                spectra.setdefault(h,z)
    finally:
        book.close()
    assert len(spectra)==3194
    # Generic edges and peaks with a 5% floor. These are colour stress tests.
    edges = np.array([1./(1.+np.exp((NM-nm)/13.)) for nm in range(430,641,30)])
    peaks = np.array([np.exp(-.5*((NM-nm)/25.)**2) for nm in range(430,641,30)])
    colours = .05+.90*np.vstack([edges,1.-edges,peaks])
    assert len(colours)==24
    return np.vstack([list(spectra.values()),colours,np.full((1,len(NM)),.2)])


def lights(root,xyz):
    spd = literal(root/'light.py','DATA_ILLUMINANTS_CIE')
    def norm(w):
        return w/(w@xyz[:,1])
    def bb(t):
        return norm((NM/550.)**-5/np.expm1(1.438776877e7/NM/t))
    for t in (2350,2500,2700,2950,3100,3250,3500,3750,4000,4250):
        yield 'BB'+str(t),'warm',bb(t)
    for label,a,b in [('dayLamp',bb(2700),norm(sample(spd['D65']))),
                      ('ledFl',norm(sample(spd['LED-V2'])),norm(sample(spd['FL11'])))]:
        for i in (20,40,60,80):
            yield label+str(i),'mixed',((100-i)*a+i*b)/100


def signal(x,light,s):
    a = light[:,None]*s
    return unit(a.sum(axis=0)),x@(a/a.sum(axis=0))
