"""Tsar Bomba, remastered. Local units are NKDR-E's (x1.2 in game); nose +Z, top +Y."""
import sys,os; sys.path[:0]=[os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np, cv2, mufull
from kit import *
W,Hh=2048,4096; S=1.2; G="C:/Program Files (x86)/Steam/steamapps/common/Kerbal Space Program/GameData/"
M=Mesh(); alb=np.full((Hh,W,3),.2,np.float32); spc=np.full((Hh,W),.2,np.float32); nrm=np.zeros((Hh,W,3),np.float32); nrm[...,2]=1
uvp=lambda x,y:np.stack([np.asarray(x)/W,1-np.asarray(y)/Hh],-1)
# ---- body profile: NKDR's silhouette, smoothed, with four raised strap rings
from numpy import interp
ctl=np.array([(3.24,.50),(3.09,.635),(2.8,.785),(2.45,.915),(2.1,1.022),(1.8,1.078),(1.5,1.1),(.2,1.1),(0,1.096),(-.3,1.068),(-2.3,.7)])
z=np.r_[np.linspace(3.24,1.5,26),np.linspace(1.5,.2,6),np.linspace(.2,-.5,8),np.linspace(-.5,-2.3,10)]
from scipy.interpolate import PchipInterpolator
rad=PchipInterpolator(ctl[::-1,0],ctl[::-1,1])
straps=[1.72,.1,-1.0,-2.2]; SW=.045; SH=.012
for s in straps: z=z[abs(z-s)>SW+.02]; z=np.r_[z,s-SW-.006,s-SW,s+SW,s+SW+.006]
z=np.unique(z.round(5))[::-1]; r=rad(z)+SH*sum((abs(z-s)<=SW+1e-6) for s in straps)
def lathe(z,r,chart,seg=96,out=1,a0=-90,hard=22):
    """chart=(x0,y0,w,h); v runs along arc length. Returns cumulative arc length."""
    L=np.r_[0,np.cumsum(np.hypot(np.diff(z),np.diff(r)))]; d=np.c_[np.diff(z),np.diff(r)]; d/=np.linalg.norm(d,axis=1)[:,None]; sn=np.c_[d[:,1],-d[:,0]] # (nz,nr)
    rings=[]
    for i in range(len(z)):
        a=sn[max(i-1,0)]; b=sn[min(i,len(sn)-1)]
        if (a*b).sum()<np.cos(np.radians(hard)): rings+=[(i,a),(i,b)]
        else: rings.append((i,a+b))
    th=np.radians(a0+np.linspace(0,360,seg+1)); x0,y0,w,h=chart
    R=np.array([r[i] for i,_ in rings])[:,None]; Z=np.array([z[i] for i,_ in rings])[:,None]; N=np.array([n/np.linalg.norm(n) for _,n in rings])*out
    V=np.dstack([R*np.cos(th),R*np.sin(th),Z+0*th]); Nn=np.dstack([N[:,1:]*np.cos(th),N[:,1:]*np.sin(th),N[:,:1]+0*th])
    U=uvp(x0+w*np.linspace(0,1,seg+1)[None]+0*R, y0+h*np.array([L[i] for i,_ in rings])[:,None]/L[-1]+0*th)
    M.add(V,Nn,U,grid(seg+1,len(rings))); return L
BODY=(0,0,2048,2240); Lb=lathe(z,r,BODY)
TUBE=(0,2256,1330,560); zt=np.array([-2.3,-4.08,-4.12,-4.15]); rt=np.array([.7,.7,.695,.675]); lathe(zt,rt,TUBE)
INNER=(1346,2256,686,150); lathe(np.array([-4.15,-3.95]),np.array([.675,.665]),INNER)
def disc(z0,rr,chart,dome,sgn,rings=7,seg=96):
    """Cap with a dome; planar UV."""
    q=np.linspace(0,1,rings); th=np.linspace(0,2*np.pi,seg+1); R=rr*q[:,None]; pw=2.75 if sgn>0 else 2; Z=z0+sgn*dome*(1-(R/rr)**pw)
    V=np.dstack([R*np.cos(th),R*np.sin(th),Z+0*th]); sl=pw*dome*(R/rr)**(pw-1)/rr; N=np.dstack([sl*np.cos(th),sl*np.sin(th),sgn+0*R*th])
    x0,y0,w,h=chart; k=.5*.94/rr; M.add(V,N,uvp(x0+w*(.5-sgn*k*V[...,0]),y0+h*(.5-k*V[...,1])),grid(seg+1,rings))
NOSE=(0,3408,640,640); disc(3.24,.50,NOSE,.193,1)
BACK=(656,3408,640,640); disc(-3.95,.665,BACK,.07,-1)
# ---- fins (same outline as the original)
out=np.array([(.686,-2.53),(1.15,-2.53),(1.25,-2.565),(1.335,-2.64),(1.39,-2.74),(1.409,-2.86),(1.409,-4.04),(1.37,-4.1),(.686,-4.1)])
c=np.array([1.0,-3.35]); ins=out.copy(); ins[1:-1]+= (c-out[1:-1])/np.linalg.norm(c-out[1:-1],axis=1)[:,None]*.035; ins[0]+=(0,-.03); ins[-1]+=(0,.03)
FIN=lambda k:(8+k*336,2832,320,560); PX=300; T=.026
def finuv(k,p): x0,y0,_,_=FIN(k); return uvp(x0+14+(p[:,0]-.66)*PX*1.2, y0+14+(-2.53-p[:,1])*PX*1.12)
for f in range(3):
    a=np.radians(-90+120*f); e=np.array([np.cos(a),np.sin(a),0]); g=np.array([-np.sin(a),np.cos(a),0]); ez=np.array([0,0,1.])
    P=lambda p,t:p[:,:1]*e+p[:,1:]*ez+t*g
    for s in (1,-1):
        k=2*f+(s<0); n=len(out); M.add(P(ins,s*T),np.tile(s*g,(n,1)),finuv(k,ins),[(0,i,i+1) for i in range(1,n-1)])
        for i in range(n-1):
            q=np.array([ins[i],ins[i+1],out[i],out[i+1]]); ed=out[i+1]-out[i]; o=np.array([-ed[1],ed[0]])/np.linalg.norm(ed); o*=np.sign((o*((out[i]+out[i+1])/2-c)).sum())
            nn=(o[0]*e+o[1]*ez)*.6+s*g*.8; V=np.r_[P(q[:2],s*T),P(q[2:],s*T*.35)]; M.add(V,np.tile(nn,(4,1)),finuv(k,q),[(0,1,2),(1,3,2)])
            if s>0: V=np.r_[P(q[2:],T*.35),P(q[2:],-T*.35)]; q2=np.r_[q[2:],q[2:]+o*.02]; M.add(V,np.tile(o[0]*e+o[1]*ez,(4,1)),finuv(k,q2),[(0,1,2),(1,3,2)])
# ---- suspension saddles and lugs on top, fin root brackets
MISC=(1312,3408,720,640)
def box(cen,ax,half,tile):
    ax=np.array(ax,float); x0,y0=MISC[0]+(tile%4)*180+6,MISC[1]+(tile//4)*160+6
    for i in range(3):
        for s in (1,-1):
            j,k=(i+1)%3,(i+2)%3; cr=np.array([(-1,-1),(1,-1),(-1,1),(1,1)]); V=np.array(cen)+s*ax[i]*half[i]+cr[:,:1]*ax[j]*half[j]+cr[:,1:]*ax[k]*half[k]
            m=max(half[j],half[k]); M.add(V,np.tile(s*ax[i],(4,1)),uvp(x0+84+cr[:,0]*80*half[j]/m,y0+74+cr[:,1]*70*half[k]/m),[(0,1,2),(1,3,2)])
def torus(cen,ax,up,R,rr,tile,nu=20,nv=10):
    a=np.linspace(0,np.pi,nu)[None]; b=np.linspace(0,2*np.pi,nv+1)[:,None]; ax,up=np.array(ax,float),np.array(up,float); w=np.cross(ax,up)
    d=np.cos(a)[...,None]*ax+np.sin(a)[...,None]*up; N=np.cos(b)[...,None]*d+np.sin(b)[...,None]*w; x0,y0=MISC[0]+(tile%4)*180+6,MISC[1]+(tile//4)*160+6
    M.add(np.array(cen)+R*d+rr*N,N,uvp(x0+160*a/np.pi+0*b,y0+140*b/2/np.pi+0*a),grid(nu,nv+1))
X,Y,Z_=np.eye(3)
for i,zc in enumerate((1.28,.38)):
    box((0,1.1,zc),(X,Y,Z_),(.16,.022,.11),i); torus((0,1.118,zc),Z_,Y,.055,.017,2+i)
for f in range(3):
    a=np.radians(-90+120*f); e=np.array([np.cos(a),np.sin(a),0]); g=np.array([-np.sin(a),np.cos(a),0])
    for s in (1,-1): box(e*.715+g*s*.045-Z_*3.32,(e,g,Z_),(.022,.022,.68),4+2*f+(s<0))
mesh=M.done()
# ================= painting: each chart supplies world position (in game metres), a height field and metres/pixel
def finish(ch,P,H,mu,mv,paint,wear,dirt,streak,ink=None,inkc=None,metal=False,seed=0):
    x0,y0,w,h=ch; lo=noise(P,.55,4,1+seed); mid=noise(P,3.2,4,2+seed); hi=noise(P,38,3,3+seed); grain=noise(P,170,2,4+seed)
    H=H+.0016*(lo-.5)+.00035*(hi-.5)                                        # dents from handling, orange-peel paint
    base=np.array(paint,np.float32)*(1+.34*(lo-.5)+.20*(mid-.5)+.05*(grain-.5))[...,None]
    if ink is not None: a=(ink*ss(.27,.45,hi))[...,None]*.9; base=base*(1-a)+np.array(inkc)*a
    concave=cv2.GaussianBlur(H.astype("f4"),(0,0),5)-H; cav=np.clip(concave/.0016,0,1); edge=np.clip(-concave/.0016,0,1)
    d=np.clip(dirt*(.35+1.1*mid)+.55*cav+streak,0,1)[...,None]; base=base*(1-.62*d)+np.array([.085,.07,.052])*.62*d
    we=np.clip(wear+.75*edge-.25,0,2)+(hi-.5)*.9+(mid-.5)*.8; prim=ss(.62,.70,we)[...,None]; bare=ss(.80,.88,we)[...,None]   # paint -> primer -> bare metal
    base=base*(1-prim)+np.array([.22,.17,.11])*prim; base=base*(1-bare)+np.array([.40,.40,.39])*bare*(.8+.4*grain[...,None])
    g=(.30+.16*(mid-.5)-.2*d[...,0])*(1-prim[...,0])+.12*prim[...,0]; g=g*(1-bare[...,0])+.62*bare[...,0]
    if metal: g=g+.12
    sl=np.s_[y0:y0+h,x0:x0+w]; alb[sl]=np.clip(base,0,1); spc[sl]=np.clip(g,.03,1); nrm[sl]=height_normal(H,mu,mv)
def dots(c,rad,ht,sh,m=(1,1)):
    """Domed fasteners at pixel centres c; m = metres per px (x,y)."""
    H=np.zeros(sh,np.float32); K=int(rad/min(m))+3
    for x,y in c:
        xi,yi=int(x),int(y); ys=np.arange(max(0,yi-K),min(sh[0],yi+K+1)); xs=np.arange(max(0,xi-K),min(sh[1],xi+K+1)); q=np.hypot((xs[None]-x)*m[0],(ys[:,None]-y)*m[1])/rad
        H[np.ix_(ys,xs)]=np.maximum(H[np.ix_(ys,xs)],ht*np.sqrt(np.clip(1-q**2,0,1)))
    return H
rng=np.random.default_rng(602); PAINT=(.47,.48,.45)
# body
x0,y0,w,h=BODY; sl=(np.arange(h)+.5)/h*Lb[-1]; zz=interp(sl,Lb,z); rr=interp(sl,Lb,r); th=-90+360*(np.arange(w)+.5)/w; TH=np.radians(th)[None]; ZZ=zz[:,None]; 
P=np.dstack([rr[:,None]*np.cos(TH),rr[:,None]*np.sin(TH),ZZ+0*TH])*S; mu=(2*np.pi*rr*S/w)[:,None]; mv=Lb[-1]*S/h
row=lambda zq:np.interp(-zq,-zz,np.arange(h)); col=lambda d:((d+90)%360)/360*w
H=np.zeros((h,w),np.float32); streak=np.zeros_like(H); wear=np.zeros_like(H); ink=np.zeros_like(H)
line=lambda q,wd:np.clip(1-np.abs(q)/wd,0,1)**.5
seams=[2.9,2.35,1.05,-.45,-1.62]
for s in seams: H-=.003*line((ZZ-s)*S+0*TH,.008)
D=lambda d:((th-d+180)%360-180)[None]*np.pi/180*rr[:,None]*S                 # metres around from angle d
for d,a,b in [(20,2.9,1.05),(160,2.9,1.05),(-70,2.35,-.45),(70,1.05,-2.2),(-20,-.45,-2.2),(200,-.45,-2.2),(-100,1.05,-1.62)]: H-=.003*line(D(d),.008)*((ZZ<a)&(ZZ>b))
pts=[]
for s in seams+straps:
    for off in ((-.045,.045) if s in seams else (0,)):
        n=int(2*np.pi*interp(-s,-z,r)*S/(.075 if s in seams else .15)); pts+=[(w*(i+.5)/n,row(s+off)) for i in range(n)]
for y in range(0,h,1):pass
Hr=np.zeros_like(H)
for (x,y) in pts:
    m=float(mu[min(int(y),h-1),0]); rad_=.0085 if True else 0; K=int(rad_/min(m,mv))+2; yi,xi=int(y),int(x); ys=np.clip(np.arange(yi-K,yi+K+1),0,h-1); xs=np.arange(xi-K,xi+K+1)
    q=np.hypot((xs[None]-x)*m,(ys[:,None]-y)*mv)/rad_; B=.0032*np.sqrt(np.clip(1-q**2,0,1)); ix=np.ix_(ys,xs%w); Hr[ix]=np.maximum(Hr[ix],B)
H+=Hr
def hatch(d,zc,hw,hl,raised=True):
    global H,streak
    a,b=np.abs(D(d)),np.abs((ZZ-zc)*S); rc=.035; q=np.hypot(np.maximum(a-hw+rc,0),np.maximum(b-hl+rc,0))+np.minimum(np.maximum(a-hw+rc,b-hl+rc),0)-rc   # signed distance
    H+=.004*ss(.004,-.004,q)-.003*line(q-.006,.007); per=[]
    for t in np.arange(-1,1.01,2/max(2,round(2*hl/.09))): per+=[(s*(hw-.028),t*(hl-.028)) for s in (-1,1)]
    for t in np.arange(-1,1.01,2/max(2,round(2*hw/.09))): per+=[(t*(hw-.028),s*(hl-.028)) for s in (-1,1)]
    for (u,v) in per: H+=.0028*np.sqrt(np.clip(1-((D(d)-u)**2+((ZZ-zc)*S-v)**2)/.0085**2,0,1))
    # grime washed down from the hatch's lower edge: "down" is toward -Y, i.e. away from the top along the circumference
    sgn=1 if np.cos(np.radians(d))<0 else -1; run=D(d)*sgn-hw; streak+=.55*ss(0,.02,run)*np.exp(-np.clip(run,0,9)/.42)*(b<hl)*ss(.45,.72,noise(P,1,3,77,(.9,.9,.045)))
hatch(8,.62,.20,.26); hatch(172,.62,.20,.26); hatch(35,-1.28,.15,.20); hatch(145,-1.28,.15,.20); hatch(0,2.0,.13,.13); hatch(180,2.0,.13,.13); hatch(90,-.75,.22,.17); hatch(-90,1.4,.22,.30)
# general run-off: starts at the strap rings' bolts and seams, only on the flanks, always downward
flank=np.abs(np.cos(TH)); rain=ss(.56,.80,noise(P,1,4,55,(2.6,2.6,.035)))*flank*ss(-1.05,.2,np.sin(TH)+0*ZZ); streak+=.44*rain
back=ss(.60,.85,noise(P,1,4,56,(.05,.05,1.6))); streak+=.24*back
wear+=.28*ss(.12,.03,np.abs(np.hypot(D(90),(ZZ-.83)*S*.55)-.35)) + .34*ss(-.80,-.97,np.sin(TH))*(np.abs(ZZ-.9)<.16) + .34*ss(-.80,-.97,np.sin(TH))*(np.abs(ZZ+.35)<.14)   # hoist and the two trolley cradles
wear+=.30*ss(2.7,3.3,ZZ)
dirt=.22+.36*ss(-.25,-1,np.sin(TH))+.12*ss(-.4,-2.2,ZZ)
def stamp(d,zc,s,size,nose_left,mode=90):
    """Text read from outside, running along the bomb; size = cap height in metres."""
    px=64; T_=text(s,px); k=size*1.38/px; m=float(mu[int(row(zc)),0]); T_=cv2.resize(T_,(max(1,int(T_.shape[1]*k/mv)),max(1,int(T_.shape[0]*k/m))),interpolation=cv2.INTER_AREA)
    T_=np.rot90(T_,1 if nose_left else -1)[::-1]; yy=int(row(zc)-T_.shape[0]/2); xx=(int(col(d)-T_.shape[1]/2)+np.arange(T_.shape[1]))%w; ink[np.ix_(np.arange(yy,yy+T_.shape[0]),xx)]=np.maximum(ink[np.ix_(np.arange(yy,yy+T_.shape[0]),xx)],T_)
SIDES=((0,False),(180,True))
for d,nl in SIDES:
    up=1 if d==0 else -1
    stamp(d+up*36,.55,"АН602",.26,nl); stamp(d+up*-16,1.36,"НЕ КАНТОВАТЬ",.065,nl); stamp(d+up*-20,1.36,"МАССА 26500 кг",.05,nl); stamp(d+up*14,-1.95,"ОСТОРОЖНО",.06,nl); stamp(d+up*40,1.38,"СТРОП",.055,nl)
    ink=np.maximum(ink,((np.abs(np.hypot(D(d+up*-2),(ZZ-.1-.22)*S)-.045)<.006)|((np.hypot(D(d+up*-2),(ZZ-.32)*S)<.045)&(D(d+up*-2)*(ZZ-.32)>0))).astype(np.float32))   # centre of gravity mark
finish(BODY,P,H,mu,mv,PAINT,wear,dirt,streak,ink,(.035,.035,.04))
b=alb[:h]; q=ss(.13,.125,np.abs(ZZ-2.62))*ss(.33,.37,.30*noise(P,45,3,9)+.35*noise(P,9,5,19,(1,1,2.5))+.35*noise(P,2.2,3,29)); q=np.maximum(q*ss(.30,.36,noise(P,14,4,39)),0); red=np.array([.36,.045,.03]); alb[:h]=b*(1-q[...,None]*.9)+(red*(b.mean(2,keepdims=True)/.40))*q[...,None]*.9      # warning band
# tail tube
x0,y0,w,h=TUBE; zz=np.linspace(-2.3,-4.17,h)[:,None]; TH=np.radians(-90+360*(np.arange(w)+.5)/w)[None]; P=np.dstack([.7*np.cos(TH)+0*zz,.7*np.sin(TH)+0*zz,zz+0*TH])*S; mu=2*np.pi*.7*S/w; mv=1.87*S/h
ry=lambda q:(-2.3-q)/1.87*h; H=np.zeros((h,w),np.float32)
for s in (-2.47,-3.3,-4.02): H-=.003*line((zz-s)*S+0*TH,.008)
H+=dots([(w*(i+.5)/56,ry(q)) for q in (-2.43,-2.51,-3.26,-3.34,-3.98,-4.06) for i in range(56)],.0085,.0032,(h,w),(mu,mv))
near=np.min([np.abs((np.degrees(TH)-a+180)%360-180) for a in (-90,30,150)],0); dirt=.28+.45*ss(16,3,near)+.3*ss(-3.7,-4.15,zz); rain=.3*ss(.56,.8,noise(P,1,4,55,(2.6,2.6,.035)))*np.abs(np.cos(TH))
finish(TUBE,P,H,mu,mv,PAINT,.25*ss(-4.0,-4.15,zz)+0*TH,dirt,rain)
x0,y0,w,h=INNER; yy,xx=np.mgrid[:h,:w]; finish(INNER,np.dstack([xx*.006,yy*.006,0*xx+9.]),np.zeros((h,w),np.float32),.006,.002,(.10,.10,.09),0*xx,.6+0*xx,0*xx)
# fins
for k in range(6):
    x0,y0,w,h=FIN(k); yy,xx=np.mgrid[:h,:w].astype(np.float32); R=(xx-14)/(PX*1.2)+.66; Zq=-2.53-(yy-14)/(PX*1.12); mu,mv=S/(PX*1.2),S/(PX*1.12); P=np.dstack([R*S,Zq*S,0*R+k*3.])
    H=np.zeros((h,w),np.float32)
    for q in (-2.9,-3.32,-3.74): H+=.004*ss(.030,.024,np.abs(Zq-q)*S)                  # stiffeners
    ins_=np.minimum.reduce([(1.409-R),(-2.53-Zq),(Zq+4.1)]); H-=.003*line((ins_-.07)*S,.007)
    cx=lambda q:(q-.66)*PX*1.2+14; cy=lambda q:(-2.53-q)*PX*1.12+14
    H+=dots([(cx(a),cy(b)) for b in (-2.9,-3.32,-3.74) for a in np.arange(.80,1.33,.055)]+[(cx(1.375),cy(b)) for b in np.arange(-2.85,-4.05,-.06)]+[(cx(a),cy(-4.065)) for a in np.arange(.8,1.36,.055)],.008,.003,(h,w),(mu,mv))
    finish(FIN(k),P,H,mu,mv,PAINT,.42*ss(.035,0,ins_),.22+.4*ss(.86,.70,R),.35*ss(.5,.8,noise(P,1,4,60+k,(.05,1.5,1))))
# nose cap and rear cover
for ch,rr_,nose in ((NOSE,.5,1),(BACK,.665,0)):
    x0,y0,w,h=ch; yy,xx=np.mgrid[:h,:w]; k=w*.47/rr_; X_,Y_=(xx-w/2)/k*S,-(yy-h/2)/k*S; R=np.hypot(X_,Y_); m=S/k; P=np.dstack([X_,Y_,0*X_+(4.1 if nose else -5)]); H=np.zeros((h,w),np.float32); rg=(.16,.43) if nose else (.25,.60)
    for q in rg: H-=.003*line(R-q,.007)
    H+=.005*ss(rg[0],rg[0]-.02,R)
    H+=dots([(w/2+(q*np.cos(t))/m,h/2+(q*np.sin(t))/m) for q,n in ((rg[0]-.035,12),(rg[1]+.05,36),(rg[1]-.05,36)) for t in np.arange(n)*2*np.pi/n],.0085,.0032,(h,w),(m,m))
    finish(ch,P,H,m,m,PAINT if nose else (.20,.21,.19),(.42*ss(.5,.1,R) if nose else 0*R),(.2 if nose else .45)+.0*R,.3*ss(.55,.8,noise(P,1,4,91,(.05,1.6,1)))*(R>rg[0]))
x0,y0,w,h=MISC; yy,xx=np.mgrid[:h,:w]; P=np.dstack([xx*.004,yy*.004,0*xx+20.]); H=np.zeros((h,w),np.float32); finish(MISC,P,H,.004,.004,(.16,.17,.16),.33+0*xx,.35+0*xx,0*xx,metal=True)
# ================= output
def srgb(x): return np.where(x<=.0031308,12.92*x,1.055*np.clip(x,1e-6,1)**(1/2.4)-.055)
o=sys.argv[1]; os.makedirs(o,exist_ok=True); a=(np.dstack([srgb(alb)[...,::-1],spc])*255+.5).clip(0,255).astype("u1"); cv2.imwrite(o+"/tsar-bomba.png",a); n=((nrm*.5+.5)*255+.5).astype("u1"); cv2.imwrite(o+"/tsar-bomba-NRM.png",n[...,::-1])
orig=mufull.read(G+"NKDR/parts/Bomb/Tsar Bomba/model.mu"); cyl=orig["root"]["children"][0]; n0=cyl["mesh"]; f=n0["tris"][0]; g=np.cross(n0["v"][f[:,1]]-n0["v"][f[:,0]],n0["v"][f[:,2]]-n0["v"][f[:,0]]); print("original winding outward:",((g*n0["n"][f[:,0]]).sum(1)>0).mean().round(3))
cyl["mesh"]=mesh; cyl["mat"]=[0]      # original node layout and convex collider stay
I=((1.,1.),(0.,0.)); orig["mats"]=[("tsar-bomba","KSP/Bumped Specular",[("_MainTex",4,(0,*I)),("_BumpMap",4,(1,*I)),("_Color",0,(1.,1.,1.,1.)),("_SpecColor",1,(.5,.5,.5,1.)),("_Shininess",3,.35)])]; orig["tex"]=[("tsar-bomba.png",0),("tsar-bomba-NRM.png",1)]
mufull.write(orig,o+"/tsar-bomba.mu"); mufull.show(mufull.read(o+"/tsar-bomba.mu")); print("verts",len(mesh["v"]),"tris",len(mesh["tris"][0]))
np.savez(o+"/../tsar-preview.npz",v=mesh["v"],n=mesh["n"],uv=mesh["uv"],f=mesh["tris"][0],ov=n0["v"],on=n0["n"],ouv=n0["uv"],of=f)
cv2.imwrite(o+"/../tsar-atlas.jpg",cv2.resize(np.hstack([a[...,:3],n[...,::-1]]),None,fx=.3,fy=.3,interpolation=cv2.INTER_AREA))
