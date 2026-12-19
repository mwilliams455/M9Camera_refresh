"""Diagnostic summary of original JPEGs. Decode reduced JPEG blocks with their matrix ICC profiles."""
import struct,json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from collections import defaultdict

def readjpeg(p):
    with Image.open(p) as im:
        meta = im.getexif()
        side = meta.get_ifd(34665)
        orient = meta.get(274,1)
        icc=im.info['icc_profile']
        tags={t:icc[o:o+s] for t,o,s in [struct.unpack_from('>4sII',icc,132+j*12) for j in range(struct.unpack_from('>I',icc,128)[0])]}
        M=np.array([struct.unpack('>iii',tags[t][8:20]) for t in [b'rXYZ',b'gXYZ',b'bXYZ']]).T/65536
        assert all(tags[t]==tags[b'rTRC'] for t in [b'gTRC',b'bTRC'])
        assert tags[b'rTRC'][:4]==b'para' and tags[b'rTRC'][8:10]==b'\0\4'
        g,a,b,c,d,e,f=np.array(struct.unpack_from('>7i',tags[b'rTRC'],12))/65536.
        x=np.arange(256)/255.
        trc=np.where(x>=d,(a*x+b)**g+e,c*x+f)
        im.draft('RGB',(im.width//8,im.height//8))
        rgb=np.asarray(im)
        assert orient in (1,6)
        if orient==6:rgb=np.rot90(rgb,-1)
        assert rgb.shape==(512,384,3)
        # PCS XYZ D50 from each file's matrix and transfer functions
        xyz=(trc[rgb]@M.T)/M.sum(axis=1)
        x,y,z=np.where(xyz>(6/29)**3,np.cbrt(xyz),xyz*(29/6)**2/3+4/29).transpose(2,0,1)
        lab=np.stack([116*y-16,500*(x-y),200*(y-z)],axis=-1)
        return dict(lab=lab,seconds=float(side[33434]),iso=float(side[34855]),f=float(side[33437]),
                    profile='P3' if M[0,0]>.5 else 'sRGB',time=side[36867][-8:])
def norm(ab):
    return np.linalg.norm(ab,axis=-1)
def hue(ab):
    return np.degrees(np.arctan2(ab[...,1],ab[...,0]))%360
def wrap(h):return (h+180)%360-180
def audit(folder):
    files=sorted(folder.glob('*.dng'))
    ref=sorted(p for p in folder.glob('*.jpg') if '_M9_' not in p.name)
    assert len(files)==18 and len(ref)==8
    for i,f in enumerate(files,1):
        j=json.loads((folder/(f.stem+'_M9_PRIMARY.json')).read_bytes())
        r=j['renderer']
        log=r['m9Compare466']
        assert log['extrasPublished'] and log['decision']=='SCORED'
        assert r['tungstenGuardEnabled']==False and r['leicaSaturationLevel']==r['leicaContrastLevel']=='Standard'
        assert log['preLimit']==log['postLimit']
        assert j['dngSaved'] and j['jpegSaved']
        a,b,c=[np.array([log[t+'_neutral'+ch] for ch in 'RGB']) for t in 'ABC']
        assert np.array_equal(b,c) and max(abs(b-log['proposedRGB']))<1.e-6
        assert all(log[k].startswith(f.stem+'_'+k+'_') for k in 'ABC')
        pair={k:readjpeg(folder/log[k]) for k in 'ABC'}
        assert len({(d['iso'],d['seconds'],d['f'],d['time'],d['profile']) for d in pair.values()})==1
        assert pair['A']['profile']=='sRGB'
        if i>10: pair['X']=readjpeg(ref[i-11])
        yield i,f,j,r,log,a,b,pair

def delta(ref,alt,mask):
    a,b=ref[mask],alt[mask]
    dist=norm(b-a)
    return [float(np.median(dist)),float(np.percentile(dist,90)),float(np.median(b[:,0]-a[:,0])),float(np.median(b[:,2]-a[:,2]))]
def stats(pair):
    a,b,c=[pair[k]['lab'] for k in 'ABC']
    mask=(a[...,0]>=10)&(a[...,0]<=92)
    m={'coverage':float(mask.mean())}
    for k,x,y in [('ab',a,b),('bc',b,c)]:
        for metric,v in zip(('med','p90','dL','db'),delta(x,y,mask)):m[k+metric]=v
    return m
def colours(pair):
    a,b,c=[pair[k]['lab'] for k in 'ABC']
    mid=(a+b+c)/3
    y,x=np.indices(b.shape[:2])
    v=mid[:,:,1:]; h=hue(v)
    good=(mid[:,:,0]>=15)&(mid[:,:,0]<=90)
    for name,mask in (
            ('sky',good&(y<.50*512)&(h>205)&(h<295)&(v[:,:,1]<-7)),
            ('green',good&(y>.48*512)&(h>95)&(h<165)&(norm(v)>10))):
        if mask.sum()<1500:continue
        q=dict(area=name,n=int(mask.sum()))
        for key,o in zip('ABC',(a,b,c)):
            z=o[mask]
            q[key+'L']=float(np.median(z[:,0]))
            q[key+'C']=float(np.median(norm(z[:,1:])))
            q[key+'h']=float(np.median(hue(z[:,1:])))
        q['hDiff']=float(np.median(wrap(hue(c[mask][:,1:])-hue(b[mask][:,1:]))))
        q['cDiff']=float(np.median(norm(c[mask][:,1:])-norm(b[mask][:,1:])))
        q['lDiff']=float(np.median(c[mask][:,0]-b[mask][:,0]))
        yield q
def region(lab,x0,y0,x1,y1):
    # Coordinates in a portrait reference frame 780 x 1040
    return lab[round(y0*512/1040):round(y1*512/1040),round(x0*384/780):round(x1*384/780)]
PATCHES={
 1:dict(door=(278,78,318,208),farDoor=(340,116,357,183),radiator=(24,361,90,475),paper=(369,837,401,876),roof=(313,354,380,377),body=(293,645,362,701),pillar=(370,465,389,528),floor=(581,782,726,869)),
 2:dict(jug=(420,619,483,806),leftJug=(323,625,352,680),sill=(186,809,303,867),frame=(162,664,221,691),right=(563,550,600,649),petals=(170,417,220,470))}
def compare(pair):
    result=dict(profile=pair['X']['profile'])
    for k,m in pair.items():
        lab=m['lab']
        # Broad zones, avoid the stock watermark. Distinct exposures.
        result[k+'ex']=m['seconds']*m['iso']/m['f']**2
        for h,y0,y1 in [('top',.03,.39),('low',.60,.79),('scene',.03,.79)]:
            s=lab[round(512*y0):round(512*y1),19:365].reshape(-1,3)
            result[k+h+'L']=float(np.median(s[:,0]))
            result[k+h+'C']=float(np.median(norm(s[:,1:])))
            result[k+h+'c90']=float(np.percentile(norm(s[:,1:]),90))
    result['deltaEv']=float(np.log2(result['Xex']/result['Aex']))
    return result
def run(folder):
    results=defaultdict(list)
    for i,f,j,r,c,a,b,pair in audit(folder):
        w=r['m9SceneWhite426']['weights']
        ratio=(a[0]/b[0])/(a[2]/b[2])
        result=dict(id=i,lamp=w['lamp'],m9=w['m9'],wbRBpct=100*(ratio-1),
                    renderMs=j['renderElapsedMs'],addedMs=c['B_ms']+c['C_ms'],
                    rawClip=100*r['rawHardClipFraction'],gain=r['gain'],medianGain=r['baseMedianGain'],
                    guardGain=r['tc20GuardGain'],**stats(pair))
        results['pair'].append(result)
        if i>2:
            for row in colours(pair):results['colour'].append(dict(id=i,**row))
        if i>10:results['stock'].append(dict(id=i,**compare(pair)))
        if i in PATCHES:
            for name,box in PATCHES[i].items():
                row=dict(id=i,patch=name)
                for k,m in pair.items():
                    reg=region(m['lab'],*box).reshape(-1,3)
                    x=np.median(reg,axis=0)
                    row.update({k+lbl:float(q) for lbl,q in zip(('L','a','b','chroma'),[*x,norm(x[1:])])})
                results['indoor'].append(row)
    return results

if __name__=='__main__':
    from simulate import table
    for name,rows in run(Path(sys.argv[1])).items():
        table(Path(sys.argv[2])/('field_'+name+'.csv'),rows,'--write' in sys.argv)
