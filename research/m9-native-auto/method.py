"""Camera-space calibration only. No image-space warmth, saturation or skin adjustments."""
import numpy as np
A=2856.;D65=6504.
def fraction(t,warm=A,cool=D65):
 return np.clip((1e6/np.asarray(t)-1e6/cool)/(1e6/warm-1e6/cool),0,1)
def mat(m,t):
 p=fraction(t)[...,None,None]
 return m[0]+(m[1]-m[0])*p
def norm3(n):return n/n[...,1:2]
def mv(M,x):return (M@np.asarray(x)[...,None])[...,0]
def chromaticity(XYZ):
 xyz=np.asarray(XYZ,float)
 x,y,z=xyz[...,0],xyz[...,1],xyz[...,2]
 return np.stack([4*x,6*y],-1)/(x+15*y+3*z)[...,None]
def locus(t):
 t=np.asarray(t)
 u=(.860117757+1.54118254e-4*t+1.28641212e-7*t*t)/(1+8.42420235e-4*t+7.08145163e-7*t*t)
 v=(.317398726+4.22806245e-5*t+4.20481691e-8*t*t)/(1-2.89741816e-5*t+1.61456053e-7*t*t)
 return np.stack([u,v],-1)
def tilt(t):
 a=locus(t*1.001)-locus(t*.999)
 v=np.stack([a[...,1],-a[...,0]],-1)
 return v/np.linalg.norm(v,axis=-1,keepdims=True)
def light(t,d=0):
 p=locus(t)+tilt(t)*np.asarray(d)[...,None];u,v=p[...,0],p[...,1]
 return np.stack((1.5*u/v,np.ones_like(u),(4-u-10*v)/(2*v)),-1)
def td0(xyz):
 uv=chromaticity(xyz)
 grid=uv.reshape(-1,2)
 # Find nearest point on the locus using a grid seed and 5 Newton iterations in mired.
 coarse=np.arange(60.,641.,10);tree=locus(1e6/coarse)
 t=coarse[np.argmin(np.sum((grid[:,None,:]-tree[None,:,:])**2,axis=-1),axis=1)]
 for _ in range(5):
  a=locus(1e6/t);b=locus(1e6/(t+.1));c=locus(1e6/(t-.1));slope=(b-c)*5
  t=np.clip(t-np.sum((a-grid)*slope,-1)/np.sum(slope*slope+(a-grid)*(b+c-2*a)*100,axis=-1),50,650)
 k=(1e6/t).reshape(uv.shape[:-1])
 return k,((uv-locus(k))*tilt(k)).sum(-1)
def make(m,xyz,obs):
 # Two independent measured reference lights. Calculate two log multipliers at each.
 m=np.array(m,float);xyz=np.array(xyz,float);obs=np.array(obs,float)
 if not(m.shape==(2,3,3) and obs.shape==xyz.shape==(2,3) and np.isfinite(m).all() and np.isfinite(xyz).all() and np.isfinite(obs).all() and (xyz>0).all() and (obs>0).all() and np.linalg.cond(m).max()<1e4):raise ValueError('invalid calibration')
 T,D=td0(xyz)
 if T[0]<2200 or T[1]>10000 or 1e6/T[0]-1e6/T[1]<100 or max(abs(D))>.012:raise ValueError('check illuminants')
 predicted=norm3(mv(mat(m,T),xyz))
 if np.min(predicted)<=0:raise ValueError('invalid prediction')
 s=np.log(predicted/norm3(obs))
 if np.max(abs(s))>np.log(2):raise ValueError('large adjustment')
 return (T,s)
def scale(p,t):
 if p is None:return np.ones(np.shape(t)+(3,))
 k,s=p
 return np.exp(s[1]+fraction(t,*k)[...,None]*(s[0]-s[1]))
def solve(m,n,p=None):
 # Each camera call must stop independently, even when simulating a batch.
 n=np.asarray(n,float)
 t=np.full(n.shape[:-1],4000.)
 done=np.zeros_like(t,bool)
 for _ in range(26):
  src=mat(m,t)/scale(p,t)[...,None]
  w=np.linalg.solve(src,n[...,None])[...,0];q,d=td0(w)
  done |= np.abs(1e6/q-1e6/t)<.002
  if np.all(done):return q,d,src
  t=np.where(done,t,1/(.38/t+.62/q))
 raise ValueError("Unstable camera white")
def locus_history(m,n):
 # In each well-covered bin, take the median of log shifts to the nearest
 # sensor-space neutral on the blackbody/daylight curve. Preserve scene departures.
 n=norm3(np.asarray(n))
 if len(n)<6:return None
 t,d,_=solve(m,n)
 st=1e6/np.arange(55,551,.1)
 target=norm3(mv(mat(m,st),light(st,.003*np.clip((st-4000)/1000,0,1))))
 good=(target>0).all(-1);target=target[good];st=st[good]
 lg=np.log(target);s=[]
 for a in n:
  off=lg-np.log(a)
  s.append(off[np.argmin((off*off).sum(1))])
 s=np.array(s);x=[];y=[]
 for mask in [t<=4500,t>4500]:
  if mask.sum()<3:return None
  tint=(d-.003*np.clip((t-4000)/1000,0,1))[mask]
  if abs(np.median(tint))<.010 or np.mean(np.sign(tint)==np.sign(np.median(tint)))<.8:return None
  x.append(1e6/np.median(1e6/t[mask]))
  y.append(np.median(s[mask],axis=0))
 return np.array(x),np.array(y)
def history_apply(m,n,h):
 if h is None:return solve(m,n)
 t,d,_=solve(m,n)
 S=scale(h,t);q,z,src=solve(m,n*S)
 return q,z,src/S[...,None]
