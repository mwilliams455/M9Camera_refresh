"""Load the optional project spectra and published numeric data without executing downloads."""
import ast
import csv
from hashlib import sha256, sha1
import numpy as np

from estimator import M9
from method import mat
from native_cal import unit
from simulate import DATA

DIGEST = {
    'observer.py':'a53076b9e6be4843443067986c925898d40a3c32c4eef9cb32ff08ca42e6493d',
    'chart.py':'bc9598037a33cf09ccc2916c7fbde698127f68421ca687ca2049174ca8226bbc',
    'light.py':'0f018d185192d6b09be8c38eb7516a9a11acd27cc6c2259c4f7e46eacf37a3e5',
    'skin.xlsx':'cfbb214b5ad9ceaa5a4468bf262d2761c4b323112600340eb5a27f530728b5c7',
    'responsivity.csv':'f6ef2ac8480895ccfbc0384b3e218c87cdd6b22cbba8555041a3086a7e159fd3',
}
NM = np.arange(360,741,10)
HELD = ('D50','FL11','LED-RGB1')
SCENE_SKIN = np.arange(0,1140,6)[:180]
OMITTED = np.setdiff1d(np.arange(1140),SCENE_SKIN)
CHART = np.arange(1152,1158)


def literal(path,name):
    for node in ast.parse(path.read_text(encoding='utf-8')).body:
        if isinstance(node,ast.AnnAssign) and getattr(node.target,'id',None)==name:
            return ast.literal_eval(node.value)
    raise KeyError(name)


def surfaces(root):
    from openpyxl import load_workbook
    workbook = load_workbook(root/'skin.xlsx',read_only=True,data_only=True)
    try:
        rows = workbook.active.iter_rows(values_only=True)
        assert np.array_equal(next(rows)[1:],NM)
        unique = {}
        for row in rows:
            values = np.asarray(row[1:],dtype='<f8')
            unique.setdefault(sha256(values.tobytes()).digest(),values)
    finally:
        workbook.close()
    skin = [a for k,a in unique.items() if k[0]<64]
    assert len(unique)==4334 and len(skin)==1140 and len(OMITTED)==960
    patches = literal(root/'chart.py','DATA_BABELCOLOR_AVERAGE')
    assert list(patches)[12:18]==['blue','green','red','yellow','magenta','cyan']
    chart = [sample(a) for a in patches.values()]
    return np.vstack([skin,chart,np.full((3,39),np.array([.1,.2,.5])[:,None])])


def sample(series):
    return np.interp(NM,list(series),list(series.values()))


def read_bank(name):
    with np.load(DATA/(name+'.npz'),allow_pickle=False) as d:
        return dict(d)


def load(root):
    for name,h in DIGEST.items():
        if sha256((root/name).read_bytes()).hexdigest()!=h:
            raise ValueError('Check the input revision of '+name)
    primary,peers = read_bank('primary'),read_bank('peers')
    with (DATA/'sources.csv').open() as stream:
        for row in csv.DictReader(stream):
            blob = (root/row['file']).read_bytes()
            assert sha1(f'blob {len(blob)}\0'.encode()+blob).hexdigest()==row['git_sha']
    cmf = literal(root/'observer.py','DATA_CMFS_STANDARD_OBSERVER')['CIE 1931 2 Degree Standard Observer']
    observer = np.array([cmf[k] for k in NM])
    lights = literal(root/'light.py','DATA_ILLUMINANTS_CIE')
    reflectance = surfaces(root)
    curves = np.loadtxt(root/'responsivity.csv',delimiter=',',skiprows=1)
    assert np.array_equal(curves[:,0],NM)
    qe = curves[:,-3:]*NM[:,None]
    cameras = {}
    for j,label in enumerate(primary['models']):
        cameras[str(label)] = ('primary',primary['cm'],curves[:,1+3*j:4+3*j])
    for j,label in enumerate(peers['models']):
        path = root/(label.replace(' ','_')+'_Tominaga_etal_2021.csv')
        table = np.loadtxt(path,delimiter=',',skiprows=1)
        assert np.array_equal(table[:,0],np.arange(400,701,10))
        sens = np.stack([np.interp(NM,table[:,0],col,left=0,right=0) for col in table[:,1:].T],axis=1)
        cameras[str(label)] = ('peers',peers['cm'][j],sens)
    refs,inputs = {},{}
    for i,light in enumerate(primary['lights']):
        j = list(peers['lights']).index(light)
        xyz_k = primary['xyz_kelvin'][i]
        illum = sample(lights[light])
        xyz = illum@observer
        assert abs(unit(xyz)-xyz_k[:3]).max()<1e-10
        matrix = mat(M9,xyz_k[3])
        u = unit(matrix@xyz_k[:3])
        def response(s):
            power = illum[:,None]*s
            return unit(power.sum(axis=0)),reflectance@(power/power.sum(axis=0))
        q,y = response(qe)
        um,ym = response(observer@matrix.T)
        assert abs(um-u).max()<1e-10
        sample_ids = np.r_[CHART,[1140,1141]]
        assert abs(y[sample_ids]-primary['reference'][i]).max()<1e-10
        refs[str(light)] = dict(kaf=(u,y),matrix=(u,ym),qeWhite=(q,y))
        for k,(model,(bank,cm,s)) in enumerate(cameras.items()):
            n,x = response(s)
            if bank=='primary':
                assert abs(n-primary['n'][k,i]).max()<1e-10
                assert abs(x[sample_ids]-primary['surfaces'][k,i]).max()<1e-10
            else:
                assert abs(n-peers['raw'][k-5,j,0]).max()<1e-10
            inputs[model,str(light)] = n,x
    assert len(inputs)==324
    return cameras,refs,inputs
