"""Remove just the historical tungsten multiplier after fixing the M9 Auto decision."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import numpy as np

from colour_support import prepare, probe
from common_test import inputs, PATCH, SCENE
from estimator import M9, evaluate, target
from method import mat, solve
from native_cal import unit
from simulate import ANCHORS, DATA, table
from spectral_inputs import load, read_bank, CHART, OMITTED
from split_return import cases, IDX, load_renderer
from transfer import balanced

LIGHTS = ('A','D65','LED-B1','LED-B5')
TRAIN = np.r_[CHART,1140,1141]
TEST = np.r_[OMITTED,PATCH,1165]
UNSEEN = np.r_[SCENE[:450],np.tile(CHART,25)]
AREAS = dict(skin=slice(960),colours=slice(960,970),grey=slice(970,971))
assert set(LIGHTS)==ANCHORS and len(UNSEEN)==600
assert not np.intersect1d(TEST,TRAIN).size
assert not np.intersect1d(TEST[:-1],UNSEEN).size


def anchors(model,cm,signals,refs):
    """Separate the fitted-sensor benchmark from a native matrix-only alternative."""
    from sensor_fit import fit_balanced, neutral_position
    bank = read_bank('primary')
    measured,synthetic = [],[]
    for light in LIGHTS:
        n,x = signals[model,light]
        y = refs[light]['kaf'][1][TRAIN]
        measured.append((neutral_position(n),fit_balanced(x[TRAIN],y)))
        # Recover the common observer XYZ of each training patch and white.
        # Predict balanced RAW and the neutral from the two native matrices alone.
        k = bank['xyz_kelvin'][list(bank['lights']).index(light),3]
        u,a = refs[light]['matrix']
        p = mat(cm,k) @ np.linalg.inv(mat(M9,k))
        v = p@u
        b = (a[TRAIN]*u)@p.T/v
        synthetic.append((neutral_position(v),fit_balanced(b,y)))
    return measured,synthetic


def matrices(core,meta,cm,f,pair,is_primary,proxy=False):
    from sensor_fit import combine,neutral_position
    measured,synthetic = [combine(a,neutral_position(f))[0] for a in pair]
    h = meta[0]['chart']
    if is_primary and not proxy:
        m = core.matrix(f,*meta)[0]
        b,fit = m['bare'],m['fit']
    else:
        # No phone ForwardMatrix came with the published sensitivity curves.
        k,_,src = solve(cm,f)
        b = balanced(mat(meta[0]['current'][::-1],k)@np.linalg.inv(src),f)
        fit = core.matrix(f,*meta)[0]['fit'] if is_primary else measured
    def with_fit(a):
        return np.stack(((2*a+h@b)/3,(2*a+b)/3))
    out = dict(improved=with_fit(fit),old=np.stack((h@b,b)),nativeFit=with_fit(synthetic))
    if is_primary and not proxy:
        assert abs(out['improved']-[m['sensor'],m['noChart']]).max()<1e-12
        assert abs(out['old']-[m['current'],m['bare']]).max()<1e-12
    for a in out.values():
        assert abs(a.sum(axis=2)-1).max()<1e-10
    assert abs((out['improved'][1]-out['improved'][0])*3-(b-h@b)).max()<1e-12
    out['fit'] = fit
    out['matched'] = measured
    return out


def controls(transforms,n,f):
    """Pair the retained state with each separate intervention, using the same RAW."""
    on,off = transforms['improved']
    def pair(candidate):
        return np.stack((on,candidate))
    yield 'half',pair((on+off)/2)
    yield 'fitOnly',pair(transforms['fit'])
    for i,k in enumerate('RGB'):
        a = on.copy()
        a[i] = off[i]
        yield 'drop'+k,pair(a)
    for i,k in enumerate('RGB'):
        a = off.copy()
        a[i] = on[i]
        yield 'keep'+k,pair(a)
    # Diagnostic. Here we know the true flat neutral, unlike a live phone.
    grey = n/f
    match = off*((on@grey)/(off@grey))[:,None]
    assert abs((on-match)@grey).max()<1e-12
    yield 'matchGrey',pair(match)
    # Per-sensor refit at the same 4 anchors for each primary response assumption.
    yield 'ownFit',(2*transforms['matched']+transforms['old'])/3


def render(core,v,gold=0.):
    return core.lab8(core.render(v.reshape(-1,3),gold,gold!=0.)).reshape(v.shape)


def compare(core,z,goal,scale=.5,gold=0.):
    out = render(core,z*scale,gold)
    ref = render(core,goal*scale)
    diff = out-ref
    e = np.linalg.norm(diff[:,:,1:],axis=2)
    # On skin only, report hue movement for pairs with usable chroma in both.
    a = out[:,:960]
    mask = np.min(np.linalg.norm(a[:,:,1:],axis=2),axis=0)>=5
    dh = core.wrap(core.angle(a[1])-core.angle(a[0]))
    assert mask.any()
    moves = np.linalg.norm(out[1,:,1:]-out[0,:,1:],axis=1)
    # Each row has paired errors, signed residuals, and magnitude of the change.
    for label,ids in AREAS.items():
        yield label,np.r_[e[:,ids].mean(1),diff[:,ids,1].mean(1),diff[:,ids,2].mean(1),
                          moves[ids].mean(),dh[mask].mean() if label=='skin' else 0.],e[:,ids]


def describe(rows,sample):
    a = np.stack(rows)
    on,off,a0,a1,b0,b1,step,hue = a.mean(0)
    d = a[:,1]-a[:,0]
    return dict(n=len(a),on=on,off=off,change=off-on,better=int((d < -1e-9).sum()),
                worse=int((d > 1e-9).sum()),median=np.median(d),aOn=a0,aOff=a1,bOn=b0,bOff=b1,
                move=step,hueStep=hue if sample=='skin' else '')


def score(core,meta,root):
    cameras,refs,signals = load(root)
    totals,details,patches,pairs = [defaultdict(list) for _ in range(4)]
    targets = {}
    for light,ref in refs.items():
        for name,(u,y) in ref.items():
            for layout,ids in [('mixed',SCENE),('unseen',UNSEEN)]:
                t = target(*evaluate(y[ids]*u)[1])
                targets[light,name,layout] = (y[TEST],y[TEST]*(u/t))
    for model,(bank,cm,_) in cameras.items():
        is_primary = bank=='primary'
        fits = anchors(model,cm,signals,refs)
        if model=='smooth':
            for i,(p,F) in enumerate(fits[0]):
                assert abs(p-meta[1]['loc'][i]).max()<1e-12
                assert abs(F-meta[1]['mat'][i]).max()<1e-12
        for light in refs:
            n,x = signals[model,light]
            groups = [light] if light in ANCHORS else ['all23']
            clean = prepare(cm,n)[0]
            for layout,ids in [('mixed',SCENE),('unseen',UNSEEN)]:
                raw = x[ids]*n
                info,_ = probe(raw,358,clean)
                maps,endpoints,fw = cases(n,info,raw)
                choices = dict(neutral=n,auto=fw[IDX['base','base']],inputOnly=fw[IDX['colour','base']],
                               both=fw[IDX['colour','colour']])
                if layout=='unseen':
                    choices = {k:choices[k] for k in ('auto','inputOnly')}
                start_pair = matrices(core,meta,cm,n,fits,is_primary)['improved']
                for policy,f in choices.items():
                    rgb = x[TEST]*n/f
                    transforms = matrices(core,meta,cm,f,fits,is_primary)
                    main = transforms['improved']
                    def visit(test,m=main,label='kaf',scale=.5,gold=0.):
                        goal = targets[light,label,layout][policy!='neutral']
                        z = rgb@m.transpose(0,2,1)
                        if policy=='neutral':
                            assert abs(z[:,-1]-.2).max()<1e-12
                        for sample,v,e in compare(core,z,goal,scale,gold):
                            for g in groups:
                                totals[bank,g,policy,test,sample].append(v)
                            if light in ANCHORS:
                                continue
                            if test in ('improved','nativeFit','unseen','keepB','half','fitOnly') and policy!='both':
                                details[bank,'model',model,policy,test,sample].append(v)
                            if test=='improved' and policy!='both':
                                details[bank,'lamp',light,policy,test,sample].append(v)
                                pairs[bank,policy,model,light].append(v[1]-v[0])
                                if sample=='colours':
                                    for j,w in enumerate(e.T,3):
                                        patches[bank,policy,j].append(w)
                    if layout=='unseen':
                        visit('unseen')
                        continue
                    visit('improved')
                    visit('old',transforms['old'])
                    if policy=='both':
                        continue
                    if light not in ANCHORS and policy!='neutral':
                        # Keep the same estimated endpoint. Factor out the M9 gain
                        # using the starting white, without a chart term in the gain.
                        name = 'base' if policy=='auto' else 'colour'
                        gain = unit(maps[name]@n)/target(*endpoints[name][1])
                        post = gain[None,:,None]*start_pair*(f/n)[None,None,:]
                        assert abs(post@(n/f)-gain).max()<1e-10
                        visit('postGain',post)
                    if light not in ANCHORS:
                        for test,m in controls(transforms,n,f):
                            if test=='ownFit' and not is_primary:
                                continue
                            visit(test,m)
                    visit('nativeFit',transforms['nativeFit'])
                    visit('dim',scale=.25)
                    visit('bright',scale=1.)
                    visit('gold3.5',gold=3.5)
                    visit('gold7',gold=7.)
                    visit('matrix',label='matrix')
                    if policy!='neutral':
                        visit('qeWhite',label='qeWhite')
                    if is_primary:
                        visit('proxy',matrices(core,meta,cm,f,fits,True,True)['improved'])
                    else:
                        # Second peer control uses the balanced map of the prior study.
                        from sensor_fit import combine,neutral_position
                        b = balanced(maps['base'],n)
                        F = combine(fits[0],neutral_position(f))[0]
                        visit('priorBase',np.stack(((2*F+meta[0]['chart']@b)/3,(2*F+b)/3)))
        print('Checked',model,flush=True)
    # Check that the unchanged baseline reproduces the earlier independent replay.
    with (DATA/'common_results.csv').open() as stream:
        old = next(r for r in csv.DictReader(stream) if
                   (r['bank'],r['group'],r['scene'],r['reference'],r['matrix'],float(r['level']),
                    r['sample'],r['part'])==('primary','all23','mixed','kaf','current',.5,'skin','colour'))
    for policy,field in [('auto','base'),('inputOnly','estimateOnly'),('both','joint')]:
        a = np.array(totals['primary','all23',policy,'old','skin'])
        assert abs(a[:,0].mean()-float(old[field]))<1e-6
    for (b,g,w,t,s),rows in totals.items():
        if t in ('matchGrey','postGain') and s=='grey':
            assert np.array_equal(np.array(rows)[:,0],np.array(rows)[:,1])
    assert len(pairs)==12*23*3 and all(len(x)==3 for x in pairs.values())
    summary = [dict(bank=b,group=g,white=w,test=t,sample=s,**describe(a,s))
               for (b,g,w,t,s),a in sorted(totals.items()) if g=='all23' or t=='improved']
    by_group = [dict(bank=b,kind=k,name=m,white=w,test=t,sample=s,**describe(a,s))
                for (b,k,m,w,t,s),a in sorted(details.items())]
    by_patch = []
    for (b,w,p),v in sorted(patches.items()):
        on,off = np.array(v).T
        by_patch.append(dict(bank=b,white=w,patch=p,n=len(on),on=on.mean(),off=off.mean(),
                             change=(off-on).mean(),better=int((off<on).sum()),worse=int((off>on).sum())))
    joint = []
    for b in ('primary','peers'):
        for w in ('neutral','auto','inputOnly'):
            a = np.array([v for (k,p,_,_),v in pairs.items() if k==b and p==w])
            s,c = np.sign(np.round(a[:,:2],9)).T
            joint.append(dict(bank=b,white=w,n=len(s),bothBetter=int(((s<0)&(c<0)).sum()),
                              skinOnly=int(((s<0)&(c>0)).sum()),coloursOnly=int(((s>0)&(c<0)).sum()),
                              bothWorse=int(((s>0)&(c>0)).sum()),tie=int(((s*c)==0).sum())))
    return dict(chart_summary=summary,chart_detail=by_group,chart_patches=by_patch,chart_joint=joint)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('gain-archive','firmware','spectra'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--write',type=Path)
    args = parser.parse_args()
    core = load_renderer(args.gain_archive,args.firmware)
    for name,rows in score(core,inputs(args.gain_archive),args.spectra).items():
        table((args.write or DATA)/(name+'.csv'),rows,args.write is not None)
