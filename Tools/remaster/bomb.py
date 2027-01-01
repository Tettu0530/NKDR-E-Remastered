"""Common builder for NKDR-E Remastered bombs. Geometry is in part units (before rescaleFactor); K turns it into game metres.
Nose +Z, top +Y. Each texture chart is painted from its own surface positions, so wear and run-off line up with the shape."""
import sys,os,shutil; sys.path[:0]=[os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np, cv2, mufull
from kit import *
G="C:/Program Files (x86)/Steam/steamapps/common/Kerbal Space Program/GameData/NKDR/parts/"
line=lambda q,wd:np.clip(1-np.abs(q)/wd,0,1)**.5
def srgb(x): return np.where(x<=.0031308,12.92*x,1.055*np.clip(x,1e-6,1)**(1/2.4)-.055)
class Bomb:
    def __init__(s,W,H,K=1,nf=1,bolt=(.0085,.0032),groove=(.003,.008),under=(.22,.17,.11),bare=(.40,.40,.39)):
        s.W,s.H,s.K,s.nf,s.bolt,s.groove,s.under,s.bare=W,H,K,nf,bolt,groove,under,bare; s.M=Mesh()
        s.alb=np.full((H,W,3),.2,np.float32); s.spc=np.full((H,W),.2,np.float32); s.nrm=np.zeros((H,W,3),np.float32); s.nrm[...,2]=1
    def uv(s,x,y): return np.stack([np.asarray(x)/s.W,1-np.asarray(y)/s.H],-1)
    # ---------- geometry
    def lathe(s,z,r,ch,seg=96,out=1,hard=22):
        z,r=np.asarray(z,float),np.asarray(r,float); L=np.r_[0,np.cumsum(np.hypot(np.diff(z),np.diff(r)))]; d=np.c_[np.diff(z),np.diff(r)]; d/=np.linalg.norm(d,axis=1)[:,None]; sn=np.c_[d[:,1],-d[:,0]]; G_=[]
        for i in range(len(z)):
            a,b=sn[max(i-1,0)],sn[min(i,len(sn)-1)]; G_+=[(i,a),(i,b)] if (a*b).sum()<np.cos(np.radians(hard)) else [(i,a+b)]
        th=np.radians(-90+np.linspace(0,360,seg+1)); x0,y0,w,h=ch; i_=[i for i,_ in G_]; R,Z=r[i_][:,None],z[i_][:,None]; N=np.array([n/np.linalg.norm(n) for _,n in G_])*out
        s.M.add(np.dstack([R*np.cos(th),R*np.sin(th),Z+0*th]),np.dstack([N[:,1:]*np.cos(th),N[:,1:]*np.sin(th),N[:,:1]+0*th]),s.uv(x0+w*np.linspace(0,1,seg+1)[None]+0*R,y0+h*L[i_][:,None]/L[-1]+0*th),grid(seg+1,len(G_))); return L
    def disc(s,z0,rr,ch,dome,sgn,pw=2,seg=96,rings=7):
        q=np.linspace(0,1,rings); th=np.linspace(0,2*np.pi,seg+1); R=rr*q[:,None]; Z=z0+sgn*dome*(1-(R/rr)**pw); V=np.dstack([R*np.cos(th),R*np.sin(th),Z+0*th]); sl=pw*dome*(R/rr)**(pw-1)/rr
        x0,y0,w,h=ch; k=.47/rr; s.M.add(V,np.dstack([sl*np.cos(th),sl*np.sin(th),sgn+0*R*th]),s.uv(x0+w*(.5-sgn*k*V[...,0]),y0+h*(.5-k*V[...,1])),grid(seg+1,rings))
    def poly(s,P,n,uv): P=np.asarray(P,float); s.M.add(P,np.tile(n,(len(P),1)) if np.ndim(n)==1 else n,uv,[(0,i,i+1) for i in range(1,len(P)-1)])
    def box(s,cen,ax,half,ch):
        ax=np.array(ax,float); x0,y0,w,h=ch
        for i in range(3):
            for g in (1,-1):
                j,k=(i+1)%3,(i+2)%3; cr=np.array([(-1,-1),(1,-1),(-1,1),(1,1)]); V=np.array(cen)+g*ax[i]*half[i]+cr[:,:1]*ax[j]*half[j]+cr[:,1:]*ax[k]*half[k]; m=max(half[j],half[k])
                s.M.add(V,np.tile(g*ax[i],(4,1)),s.uv(x0+w/2+cr[:,0]*w*.46*half[j]/m,y0+h/2+cr[:,1]*h*.46*half[k]/m),[(0,1,2),(1,3,2)])
    def lug(s,zc,y,R,rr,ch,nu=20,nv=10):
        a=np.linspace(0,np.pi,nu)[None]; b=np.linspace(0,2*np.pi,nv+1)[:,None]; X,Y,Z=np.eye(3); d=np.cos(a)[...,None]*Z+np.sin(a)[...,None]*Y; N=np.cos(b)[...,None]*d+np.sin(b)[...,None]*X; x0,y0,w,h=ch
        s.M.add(np.array((0,y,zc))+R*d+rr*N,N,s.uv(x0+w*a/np.pi+0*b,y0+h*b/2/np.pi+0*a),grid(nu,nv+1))
    def fin(s,a,out,T,charts,ins=.02):
        """Flat bevelled plate; out = (r,z) outline, root edge first->last. charts = one per side."""
        out=np.array(out,float); c=out.mean(0); e=np.array([np.cos(a),np.sin(a),0]); g=np.array([-np.sin(a),np.cos(a),0]); ez=np.array([0,0,1.]); I=out.copy(); I[1:-1]+=(c-out[1:-1])/np.linalg.norm(c-out[1:-1],axis=1)[:,None]*ins
        I[0]+=(0,-ins); I[-1]+=(0,ins); P=lambda p,t:p[:,:1]*e+p[:,1:]*ez+t*g; lo,hi=out.min(0),out.max(0)
        for sd,ch in zip((1,-1),charts):
            x0,y0,w,h=ch; U=lambda p:s.uv(x0+w*(.05+.88*(p[:,0]-lo[0])/(hi[0]-lo[0])),y0+h*(.05+.88*(hi[1]-p[:,1])/(hi[1]-lo[1]))); s.poly(P(I,sd*T),sd*g,U(I))
            for i in range(len(out)-1):
                q=np.array([I[i],I[i+1],out[i],out[i+1]]); ed=out[i+1]-out[i]; o=np.array([-ed[1],ed[0]])/np.linalg.norm(ed); o*=np.sign((o*((out[i]+out[i+1])/2-c)).sum()); oo=o[0]*e+o[1]*ez
                s.M.add(np.r_[P(q[:2],sd*T),P(q[2:],sd*T*.35)],np.tile(oo*.6+sd*g*.8,(4,1)),U(q),[(0,1,2),(1,3,2)])
                if sd>0: s.M.add(np.r_[P(q[2:],T*.35),P(q[2:],-T*.35)],np.tile(oo,(4,1)),U(np.r_[q[2:],q[2:]+o*ins*.6]),[(0,1,2),(1,3,2)])
        return lo,hi
    # ---------- painting
    def finish(s,ch,P,H,mu,mv,paint,wear=0,dirt=.25,streak=0,ink=None,inkc=(.035,.035,.04),gloss=.30,seed=0,chip=1):
        x0,y0,w,h=ch; f=s.nf; lo=noise(P,.55*f,4,1+seed); mid=noise(P,3.2*f,4,2+seed); hi=noise(P,38*f**.5,3,3+seed); gr=noise(P,170,2,4+seed)
        H=H+.0016/f*(lo-.5)+.00035/f*(hi-.5); base=np.asarray(paint,np.float32)*(1+.34*(lo-.5)+.20*(mid-.5)+.05*(gr-.5))[...,None]
        if ink is not None: a=(ink*ss(.27,.45,hi))[...,None]*.9; base=base*(1-a)+np.array(inkc)*a
        t=s.bolt[1]*.5; cc=cv2.GaussianBlur(H.astype("f4"),(0,0),5)-H; cav=np.clip(cc/t,0,1); edge=np.clip(-cc/t,0,1); d=np.clip(dirt*(.35+1.1*mid)+.55*cav+streak,0,1)[...,None]
        base=base*(1-.62*d)+np.array([.085,.07,.052])*.62*d; we=np.clip(wear+.75*edge-.25,0,2)*chip+(hi-.5)*.9+(mid-.5)*.8; p=ss(.62,.70,we)[...,None]; b=ss(.80,.88,we)[...,None]
        base=base*(1-p)+np.array(s.under)*p; base=base*(1-b)+np.array(s.bare)*b*(.8+.4*gr[...,None]); p,b=p[...,0],b[...,0]; g=((gloss+.16*(mid-.5)-.2*d[...,0])*(1-p)+.12*p)*(1-b)+.62*b
        q=np.s_[y0:y0+h,x0:x0+w]; s.alb[q]=np.clip(base,0,1); s.spc[q]=np.clip(g,.03,1); s.nrm[q]=height_normal(H,mu,mv)
    def dots(s,c,sh,m,H=None,wrap=False,rad=None):
        rad,ht=rad or s.bolt[0],s.bolt[1]; H=np.zeros(sh,np.float32) if H is None else H
        for x,y in c:
            mx=m[0] if np.ndim(m[0])==0 else float(m[0][min(max(int(y),0),sh[0]-1),0]); K=int(rad/min(mx,m[1]))+2; ys=np.arange(max(0,int(y)-K),min(sh[0],int(y)+K+1)); xs=np.arange(int(x)-K,int(x)+K+1)
            if not wrap: xs=xs[(xs>=0)&(xs<sh[1])]
            if len(xs)==0 or len(ys)==0: continue
            B=ht*np.sqrt(np.clip(1-(((xs[None]-x)*mx)**2+((ys[:,None]-y)*m[1])**2)/rad**2,0,1)); ix=np.ix_(ys,xs%sh[1]); H[ix]=np.maximum(H[ix],B)
        return H
    def body(s,ch,z,r,L,paint,seams=(),longs=(),rings=(),hatches=(),bands=(),text=(),cg=(),pitch=.075,dirt=.22,wear=None,gloss=.30,rain=.44,band_wear=.35,extra=None,inkc=(.035,.035,.04)):
        x0,y0,w,h=ch; K=s.K; sl=(np.arange(h)+.5)/h*L[-1]; z,r=np.asarray(z,float),np.asarray(r,float); zz=np.interp(sl,L,z); rr=np.interp(sl,L,r); deg=-90+360*(np.arange(w)+.5)/w; TH=np.radians(deg)[None]; ZZ=zz[:,None]
        P=np.dstack([rr[:,None]*np.cos(TH),rr[:,None]*np.sin(TH),ZZ+0*TH])*K; mu=(2*np.pi*np.maximum(rr,.02*r.max())*K/w)[:,None]; mv=L[-1]*K/h; row=lambda q:np.interp(-q,-zz,np.arange(h)); gd,gw=s.groove; f=s.nf
        D=lambda d:((deg-d+180)%360-180)[None]*np.pi/180*rr[:,None]*K; H=np.zeros((h,w),np.float32); st=np.zeros_like(H); ink=np.zeros_like(H)
        for q in seams: H-=gd*line((ZZ-q)*K+0*TH,gw)
        for d,a,b in longs: H-=gd*line(D(d),gw)*((ZZ<a)&(ZZ>b))
        pts=[]
        for q,off,pi in [(q,o,pitch) for q in seams for o in (-5*gw,5*gw)]+[(q,0,2*pitch) for q in rings]:
            n=max(8,int(2*np.pi*np.interp(row(q),np.arange(h),rr)*K/pi)); pts+=[(w*(i+.5)/n,row(q+off/K)) for i in range(n)]
        H+=s.dots(pts,(h,w),(mu,mv),wrap=True); run_=noise(P,f,4,55,(2.6,2.6,.035/f)); flow=noise(P,f,3,77,(.9,.9,.045/f))
        for d,zc,hw,hl in hatches:
            a,b=np.abs(D(d)),np.abs((ZZ-zc)*K); rc=min(hw,hl)*.2; q=np.hypot(np.maximum(a-hw+rc,0),np.maximum(b-hl+rc,0))+np.minimum(np.maximum(a-hw+rc,b-hl+rc),0)-rc; H+=s.bolt[1]*1.2*ss(gw/2,-gw/2,q)-gd*line(q-.7*gw,.85*gw); e=3.2*s.bolt[0]
            per=[(g*(hw-e),t*(hl-e)) for t in np.linspace(-1,1,max(3,round(2*hl/(pitch*1.2)))) for g in (-1,1)]+[(t*(hw-e),g*(hl-e)) for t in np.linspace(-1,1,max(3,round(2*hw/(pitch*1.2)))) for g in (-1,1)]
            for u,v in per: H+=s.bolt[1]*.9*np.sqrt(np.clip(1-((D(d)-u)**2+((ZZ-zc)*K-v)**2)/s.bolt[0]**2,0,1))
            rn=D(d)*(1 if np.cos(np.radians(d))<0 else -1)-hw; st+=.55*ss(0,.02,rn)*np.exp(-np.clip(rn,0,9)/(.42/f))*(b<hl)*ss(.45,.72,flow)
        st+=rain*ss(.56,.80,run_)*np.abs(np.cos(TH))+.24*ss(.60,.85,noise(P,f,4,56,(.05/f,.05/f,1.6)))
        col=np.broadcast_to(np.array(paint,np.float32),(h,w,3)).copy(); fl=ss(.33,.37,.30*noise(P,45,3,9)+.35*noise(P,9*f,5,19,(1,1,2.5))+.35*noise(P,2.2*f,3,29)) if bands else 0
        for a,b,c in bands: m=(ss(a+.006/K,a,ZZ)*ss(b-.006/K,b,ZZ)*np.maximum(fl,1-band_wear/.35)+0*TH)[...,None]; col=col*(1-m)+np.array(c,np.float32)*m
        for d,zc,t,size,nl in text:
            T=text_(t); k=size*1.38/64; i=int(row(zc)); T=cv2.resize(T,(max(1,int(T.shape[1]*k/mv)),max(1,int(T.shape[0]*k/mu[i,0]))),interpolation=cv2.INTER_AREA); T=np.rot90(T,1 if nl else -1)[::-1]; ys=np.arange(T.shape[0])+int(row(zc)-T.shape[0]/2); xs=(int(((d+90)%360)/360*w-T.shape[1]/2)+np.arange(T.shape[1]))%w
            assert ys.min()>=0 and ys.max()<h; ink[np.ix_(ys,xs)]=np.maximum(ink[np.ix_(ys,xs)],T)
        for d,zc,R in cg: a,b=D(d),(ZZ-zc)*K; q=np.hypot(a,b); ink=np.maximum(ink,((np.abs(q-R)<R*.13)|((q<R)&(a*b>0))).astype("f4"))
        dr=dirt+.36*ss(-.25,-1,np.sin(TH))+0*ZZ; we=np.zeros_like(H) if wear is None else wear(ZZ,TH)+0*H
        if extra: H,col,dr,we=extra(H,col,dr,we,ZZ,TH,D)
        s.finish(ch,P,H,mu,mv,col,we,dr,st,ink,inkc,gloss=gloss)
    def plate(s,ch,lo,hi,paint,seed,H=None,wear=.42,dirt=.22,stiff=(),bolts=None,rootdirt=.4,gloss=.3,down=0,bands=()):
        """Fin side in (r,z) space laid out by fin(). down=1 when run-off goes along z (horizontal fins show chordwise streaks instead)."""
        x0,y0,w,h=ch; K=s.K; yy,xx=np.mgrid[:h,:w].astype(np.float32); R=lo[0]+(xx/w-.05)/.88*(hi[0]-lo[0]); Z=hi[1]-(yy/h-.05)/.88*(hi[1]-lo[1]); mu,mv=(hi[0]-lo[0])*K/.88/w,(hi[1]-lo[1])*K/.88/h; P=np.dstack([R*K,Z*K,0*R+seed*3.])
        ed=np.minimum.reduce([hi[0]-R,hi[1]-Z,Z-lo[1]])*K; H=np.zeros((h,w),np.float32) if H is None else H; b=s.bolt[0]
        for q in stiff: H+=s.bolt[1]*1.2*ss(b*3.6,b*2.8,np.abs(Z-q)*K)
        px=lambda q:((q-lo[0])/(hi[0]-lo[0])*.88+.05)*w; py=lambda q:((hi[1]-q)/(hi[1]-lo[1])*.88+.05)*h
        if bolts: H+=s.dots([(px(a),py(c)) for a,c in bolts],(h,w),(mu,mv))
        col=np.broadcast_to(np.array(paint,np.float32),(h,w,3)).copy()
        s.finish(ch,P,H,mu,mv,col,wear*ss(.03/s.nf,0,ed),dirt+rootdirt*ss(.12/s.nf,0,(R-lo[0])*K),.35*ss(.5,.8,noise(P,s.nf,4,60+seed,(.05,1.5,1))),gloss=gloss,seed=seed)
    def face(s,ch,rr,paint,grooves=(),bolts=(),wear=0,dirt=.3,raised=None,seed=90,zpos=9,rain=.3,ink=None,gloss=.3):
        """Flat round face painted to match disc()."""
        x0,y0,w,h=ch; yy,xx=np.mgrid[:h,:w]; m=rr*s.K/(w*.47); X,Y=(xx-w/2)*m,-(yy-h/2)*m; R=np.hypot(X,Y); P=np.dstack([X,Y,0*X+zpos]); H=np.zeros((h,w),np.float32); gd,gw=s.groove
        for q in grooves: H-=gd*line(R-q*s.K,gw)
        if raised: H+=s.bolt[1]*1.5*ss(raised*s.K,raised*s.K-.012,R)
        H+=s.dots([(w/2+q*s.K*np.cos(t)/m,h/2+q*s.K*np.sin(t)/m) for q,n in bolts for t in np.arange(n)*2*np.pi/n],(h,w),(m,m))
        s.finish(ch,P,H,m,m,paint,wear*ss(.6,0,R/rr/s.K),dirt,rain*ss(.55,.8,noise(P,s.nf,4,91,(.05,1.6,1))),ink,gloss=gloss,seed=seed)
    def flat(s,ch,paint,seed=0,wear=.33,dirt=.35,gloss=.42,mm=.004):
        x0,y0,w,h=ch; yy,xx=np.mgrid[:h,:w]; P=np.dstack([xx*mm,yy*mm,0*xx+20.+seed]); s.finish(ch,P,np.zeros((h,w),np.float32),mm,mm,paint,wear,dirt,0*P[...,0],gloss=gloss,seed=seed)
    # ---------- output
    def save(s,out,name,src,spec=.5,shin=.35):
        os.makedirs(out,exist_ok=True); a=(np.dstack([srgb(s.alb)[...,::-1],s.spc])*255+.5).clip(0,255).astype("u1"); n=((s.nrm*.5+.5)*255+.5).astype("u1"); cv2.imwrite(f"{out}/{name}.png",a); cv2.imwrite(f"{out}/{name}-NRM.png",n[...,::-1])
        m=s.M.done(); o=mufull.read(G+src); par,old=next((p,c) for p in walk(o["root"]) for c in p["children"] if "mesh" in c); om=old.pop("mesh"); old.pop("mat"); old["col"]=("mesh",True,old["col"][2])    # the original node keeps only its collider
        x,y,z,w=old["rot"]; Rm=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]); ov=(om["v"]*old["scale"])@Rm.T+old["pos"]; on=(om["n"]/old["scale"])@Rm.T; on/=np.linalg.norm(on,axis=1,keepdims=True)
        par["children"].append(dict(name=name,pos=(0,0,0),rot=(0,0,0,1),scale=(1,1,1),children=[],mesh=m,mat=[0])); flames=[q["emitter"] for q in walk(o["root"]) if "emitter" in q]; base=len(o["tex"]); keep=o["mats"][1:] if flames else []; ktex=o["tex"][1:] if flames else []; I=((1.,1.),(0.,0.))
        o["mats"]=[(name,"KSP/Bumped Specular",[("_MainTex",4,(0,*I)),("_BumpMap",4,(1,*I)),("_Color",0,(1.,1.,1.,1.)),("_SpecColor",1,(spec,spec,spec,1.)),("_Shininess",3,shin)])]; o["mats"]+=[(a,b_,[(c,t,(v[0]+1,*v[1:]) if t==4 else v) for c,t,v in P]) for a,b_,P in keep]; o["tex"]=[(name+".png",0),(name+"-NRM.png",1)]+ktex   # flame textures move up by one, their material numbers stay
        for f,_ in ktex: shutil.copyfile(G+os.path.dirname(src)+"/"+f,f"{out}/{f}")
        mufull.write(o,f"{out}/{name}.mu"); mufull.show(mufull.read(f"{out}/{name}.mu"))
        print("new",m["v"].min(0).round(3),m["v"].max(0).round(3),"old",ov.min(0).round(3),ov.max(0).round(3),"verts",len(m["v"])); K=s.K; pv=os.path.dirname(os.path.abspath(__file__))+"/preview"; os.makedirs(pv,exist_ok=True)
        np.savez(f"{pv}/{name}.npz",v=m["v"]*K,n=m["n"],uv=m["uv"],f=m["tris"][0],ov=ov*K,on=on,ouv=om["uv"],of=om["tris"][0]); cv2.imwrite(f"{pv}/{name}-atlas.jpg",cv2.resize(np.hstack([a[...,:3],n[...,::-1]]),None,fx=.3,fy=.3,interpolation=cv2.INTER_AREA))
def walk(n):
    yield n
    for c in n["children"]: yield from walk(c)
def trefoil(a,b,R):
    """Radiation sign at local metres (a,b): returns (yellow disc mask, black mask)."""
    q=np.hypot(a,b)/R; t=np.degrees(np.arctan2(b,a)); e=.04; disc=ss(1,1-e,q); bl=(np.abs(((t-90+60)%120)-60)<30)&(q>.28)&(q<.80)
    return disc,np.maximum.reduce([bl.astype("f4"),ss(.18,.18-e,q),ss(.89,.89+e,q)*disc])
def text_(t,px=64): return text(t,px)
def with_rings(z,r,rings,sw,sh):
    """Adds raised bands (half-width sw, height sh) to a sampled profile; z descending."""
    z,r=np.asarray(z,float),np.asarray(r,float); f=lambda q:np.interp(-q,-z,r); Z=z.copy()
    for q in rings: Z=Z[abs(Z-q)>sw*1.4]; Z=np.r_[Z,q-sw*1.15,q-sw,q+sw,q+sw*1.15]
    Z=np.unique(Z.round(5))[::-1]; return Z,f(Z)+sh*sum((abs(Z-q)<=sw+1e-5) for q in rings)
