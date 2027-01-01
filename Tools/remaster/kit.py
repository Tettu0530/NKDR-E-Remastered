"""Shared pieces for NKDR-E Remastered: 3D noise, lathe/box/torus geometry, tangents, height->normal, text stamps."""
import numpy as np, cv2, numba as nb
from PIL import Image, ImageDraw, ImageFont
@nb.njit(parallel=True,fastmath=True)
def _vn(P,L):
    o=np.empty(P.shape[0],np.float32); m=L.shape[0]
    for i in nb.prange(P.shape[0]):
        f=np.floor(P[i]); a=P[i]-f; a=a*a*(3-2*a); x,y,z=int(f[0]),int(f[1]),int(f[2]); s=0.
        for c in range(8):
            X,Y,Z=c&1,c>>1&1,c>>2&1
            s+=L[(x+X)%m,(y+Y)%m,(z+Z)%m]*(a[0] if X else 1-a[0])*(a[1] if Y else 1-a[1])*(a[2] if Z else 1-a[2])
        o[i]=s
    return o
def noise(P,freq,oct=4,seed=0,stretch=(1,1,1)):
    """fBm in 0..1 at positions P (...,3); stretch>1 lengthens features on that axis."""
    L=np.random.default_rng(seed).random((64,64,64),dtype=np.float32); q=(P.reshape(-1,3)*freq/np.array(stretch)).astype(np.float64)+100
    s=0;a=.5;t=0
    for k in range(oct): s=s+a*_vn(q*2**k+k*17.3,L); t+=a; a*=.5
    return (s/t).reshape(P.shape[:-1])
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
class Mesh:
    def __init__(s): s.v=[];s.n=[];s.uv=[];s.f=[];s.c=0
    def add(s,v,n,uv,f):
        v=np.asarray(v,float).reshape(-1,3); s.v.append(v); s.n.append(np.asarray(n,float).reshape(-1,3)); s.uv.append(np.asarray(uv,float).reshape(-1,2)); s.f.append(np.asarray(f,int).reshape(-1,3)+s.c); s.c+=len(v)
    def done(s):
        v,n,uv,f=(np.concatenate(a) for a in (s.v,s.n,s.uv,s.f)); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
        a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; g=np.cross(b-a,c-a); keep=np.linalg.norm(g,axis=1)>1e-9; f,g=f[keep],g[keep]
        flip=(g*n[f].sum(1)).sum(1)<0; f[flip]=f[flip][:,::-1]      # Unity's cross(b-a,c-a) points outward (checked on NKDR's mesh)
        a,b,c=(v[f[:,i]] for i in range(3)); A,B,C=(uv[f[:,i]] for i in range(3)); d1,d2=B-A,C-A
        det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; det=np.where(abs(det)<1e-14,1e-14,det)[:,None]
        T=((b-a)*d2[:,1:]-(c-a)*d1[:,1:])/det; Bt=((c-a)*d1[:,:1]-(b-a)*d2[:,:1])/det; t=np.zeros_like(v); bt=np.zeros_like(v)
        w=np.linalg.norm(np.cross(b-a,c-a),axis=1)[:,None]
        for i in range(3):
            np.add.at(t,f[:,i],T/(np.linalg.norm(T,axis=1,keepdims=True)+1e-12)*w); np.add.at(bt,f[:,i],Bt/(np.linalg.norm(Bt,axis=1,keepdims=True)+1e-12)*w)
        t-=n*(n*t).sum(1,keepdims=True); l=np.linalg.norm(t,axis=1,keepdims=True); t=np.where(l>1e-9,t/np.maximum(l,1e-9),np.cross(n,[.3,.5,.81])); t/=np.linalg.norm(t,axis=1,keepdims=True)
        h=np.where((np.cross(n,t)*bt).sum(1)<0,-1.,1.)
        return dict(v=v.astype("f4"),uv=uv.astype("f4"),n=n.astype("f4"),t=np.c_[t,h].astype("f4"),tris=[f.astype("i4")])
def grid(nu,nv): i=(np.arange(nv-1)[:,None]*nu+np.arange(nu-1)).ravel(); return np.concatenate([np.c_[i,i+1,i+nu],np.c_[i+1,i+nu+1,i+nu]])
def height_normal(H,mu,mv):
    """H in metres, mu/mv = metres per pixel across / down. Returns tangent-space normals, +Y = up in the image."""
    gx=np.gradient(H,axis=1)/mu; gy=-np.gradient(H,axis=0)/mv; n=np.dstack([-gx,-gy,np.ones_like(H)]); return n/np.linalg.norm(n,axis=2,keepdims=True)
def text(s,px,font="bahnschrift.ttf"):
    f=ImageFont.truetype("C:/Windows/Fonts/"+font,px); b=f.getbbox(s); im=Image.new("L",(b[2]-b[0]+6,b[3]-b[1]+6)); ImageDraw.Draw(im).text((3-b[0],3-b[1]),s,255,font=f); return np.asarray(im,np.float32)/255
