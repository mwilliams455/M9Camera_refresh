"""Offline native A/D65 projections. Matrices are ordered cool, warm internally.
Each input is an effective XYZ-to-RAW matrix for this stream. No product identity,
camera profile, chart, spectrum, light label or target white is an input.
"""
import numpy as np
import method as mt
# CIE XYZ reference whites at unit Y in A, D65 order.
U=np.array([[1.0985,1.,.35585],[.95047,1.,1.08883]])
RIGHT=np.linalg.pinv(U.T)
def bind(ids,cm,cc=None,ab=None):
    if sorted(ids)!=[17,21]:raise ValueError("requires A and D65")
    cm=np.array(cm,float)
    cc=np.tile(np.eye(3),(2,1,1)) if cc is None else np.array(cc,float)
    ab=np.ones(3) if ab is None else np.array(ab,float)
    if cm.shape!=(2,3,3) or cc.shape!=cm.shape or ab.shape!=(3,) or np.any(ab<=0):raise ValueError('shape or scale')
    if any(not np.isfinite(x).all() for x in (cm,cc,ab)):raise ValueError('non-finite calibration')
    v=np.diag(ab)@cc@cm
    v=v if ids[0]==21 else v[::-1]
    check(v)
    return v
def check(M):
    M=np.asarray(M,float)
    if M.shape!=(2,3,3) or not np.isfinite(M).all() or np.any((M[::-1]@U[...,None])<=0):raise ValueError('invalid data')
    q=np.linspace(0,1,9)[:,None,None]
    if np.max(np.linalg.cond(M[0]*q+M[1]*(1-q)))>1e4:raise ValueError('unstable matrix')
def both(M,C):
    """Preserve the green row, match both R/G and B/G white ratios.
    C can be a fixed or a per-observation starting matrix."""
    A=mt.norm3(mt.mv(M[::-1],U)).T
    V=C@U.T
    V2=A*V[...,1:2,:]
    if np.any(V[...,1,:]<=0):raise ValueError('unphysical reference')
    out=C+(V2-V)@RIGHT
    if np.max(np.linalg.cond(out))>1e4:raise ValueError('ill-conditioned candidate')
    assert np.max(np.abs(out@U.T-V2))<1e-9
    return out
def unit(a):
    if not np.isfinite(a).all() or np.min(a)<=0:raise ValueError('invalid white')
    return mt.norm3(a)
def getwhite(P,n):
    return unit(mt.mv(P,n))
def matchrows(P,n,w):
    return P*(w/getwhite(P,n))[...,None]
def projections(M,N,target,history=None):
    check(M);check(target)
    N=unit(np.atleast_2d(np.array(N,float)))
    # Use the identical history row factors for every branch. No additional fit.
    if history is None: scale=np.ones_like(N)
    else:scale=mt.scale(history,mt.solve(M,N)[0])
    corrected=N*scale
    t,d,C=mt.solve(M,corrected)
    aim=mt.mat(target,t)
    P=aim@np.linalg.inv(C)*scale[...,None,:]
    yield 'base',P,t,d
    fix=both(M,M.mean(axis=0))
    L=both(M,C)
    yield 'symmetric',both(target,target.mean(axis=0))@np.linalg.inv(fix)*scale[...,None,:],t,d
    for label,V in [('local',L),('mid',fix)]:
        W=unit(mt.mv(np.linalg.inv(V),corrected))
        k,tint=mt.td0(W)
        Y=mt.mat(target,k)
        n9=unit(mt.mv(Y,W))
        Q=matchrows(P,N,n9)
        full=Y@np.linalg.inv(V)*scale[...,None,:]
        pair=both(target,Y)@np.linalg.inv(V)*scale[...,None,:]
        yield label+'_rawpair',pair,k,tint
        pair=matchrows(pair,N,n9)
        assert np.allclose(getwhite(Q,N),getwhite(full,N),atol=1e-10)
        yield label,Q,k,tint
        yield label+'_all',full,k,tint
        yield label+'_both',pair,k,tint
        if label=='local':
            yield 'colour',matchrows(full,N,getwhite(P,N)),t,d
            yield 'colour_both',matchrows(pair,N,getwhite(P,N)),t,d
def variants(M,N,target,history=None):
    out={}
    for name,p,t,d in projections(M,N,target,history):out[name]=(p,t,d)
    return out
