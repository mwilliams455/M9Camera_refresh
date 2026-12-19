"""Candidate scene test. Only observes camera neutral, unlabelled linear RAW means and Auto results."""
from native_cal import *
def gap(x,y):
    return 100*np.expm1(np.max(abs(np.log(x/y))))
def close_to_locus(t,z):
    # Same assumed offset as history. This is a diagnostic consistency check.
    return abs(z-.003*np.clip((t-4000.)/1000.,0.,1.))<=.005
def guards(N,R,info):
    a,b,c=[info[name] for name in ('base','local_both','mid_both')]
    def within(x):return 2856<=x['K']<=6504 and close_to_locus(x['K'],x['D'])
    ok=all(within(x) for x in (a,b,c))
    day=ok and min(x['K'] for x in (a,b,c))>=4500
    agree=gap(b['after'],c['after'])<=1.
    valid=(R.min(1)>0)&(R.max(1)<.9)
    dist=np.max(np.abs(np.log(np.clip(R,1e-10,None)/np.clip(R[:,1:2],1e-10,None)/N)),axis=1)
    near=(dist<=np.log(1.05))&valid
    i,j,k=[r['classes'] for r in (a,b,c)]
    near=near&(i>=0)&(j>=0)&(k>=0)
    supported=int(np.sum(near))
    switched=int(np.sum(near&(i!=j)&(j==k)))
    common=int(np.sum((i!=j)&(j==k)&(i>=0)&(j>=0)))
    majority=switched>=10 and switched*2>supported
    stable=agree and ok and supported>=10
    return dict(near=supported,switched=switched,common=common,agree=int(agree),inside=int(ok),
                allow=int(stable and majority),day=int(stable and day),dayFlip=int(stable and day and majority),
                support=int(stable and common>=10),flip=int(majority and agree))
