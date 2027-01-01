"""Nuclear Scud, remastered. Mesh units already include the original's 0.9 width; flames and node layout are the original's."""
from bomb import *
b=Bomb(2048,4096,.45,nf=1.5,bolt=(.0060,.0019),groove=(.0021,.0055),under=(.26,.20,.12))
zn=np.linspace(12.5,8.62,14); z=np.r_[zn,8.5,8.38,np.linspace(7.5,-7.9,16),-7.97,-8.0,-8.0]; r=np.r_[.1125+(12.5-zn)/4*.7875,.889,.9,[.9]*16,.9,.885,.675]
RG=(8.2,-5.0); z,r0=z,r; BODY=(0,0,1024,4096)
k=len(z)-3; zz,rr=with_rings(z[:k],r[:k],RG,.05,.012); z,r=np.r_[zz,z[k:]],np.r_[rr,r[k:]]; L=b.lathe(z,r,BODY,seg=80)
NOSE=(1040,0,256,256); b.disc(12.5,.1125,NOSE,.25,1,1.7,seg=80)
NZ=(1040,1560,992,420); zq=np.array([-8.0,-7.99,-7.6,-7.1,-6.6,-6.1,-5.75]); b.lathe(zq,np.array([.675,.655,.615,.545,.45,.34,.27]),NZ,seg=80,out=-1); TH_=(1312,0,256,256); b.disc(-5.75,.27,TH_,0,-1,seg=80)
fin=[(.885,-5.72),(.96,-5.76),(1.46,-6.42),(1.498,-6.52),(1.498,-8.42),(1.47,-8.45),(.885,-8.45)]; FC=lambda k:(1040+k%4*250,280+k//4*630,240,615); MS=[(1040+i*240,2000,230,230) for i in range(4)]
for i in range(4):
    a=np.radians(45+90*i); lo,hi=b.fin(a,fin,.022,(FC(2*i),FC(2*i+1)),.03); e=np.array([np.cos(a),np.sin(a),0]); g=np.array([-np.sin(a),np.cos(a),0]); b.box(e*.785-np.array([0,0,8.22]),(e,g,(0,0,1.)),(.105,.16,.24),MS[0])
for s_ in (0,180):                                                     # cable raceways along both flanks
    a=np.radians(s_); e=np.array([np.cos(a),np.sin(a),0]); g=np.array([-np.sin(a),np.cos(a),0]); RW=(1040+(s_>0)*130,2250,120,1830)
    for (q,n,w_) in ((.925,e,.05),):
        V=[]; 
        for f0,f1,nn in ((-1,1,e),): pass
    za,zb=7.9,-5.3; P=lambda u,t,zz_:np.array([u*np.cos(a)-t*np.sin(a),u*np.sin(a)+t*np.cos(a),zz_]); U=lambda c,f:b.uv(RW[0]+RW[2]*c,RW[1]+RW[3]*f)
    prof=[(.88,-.075),(.935,-.05),(.935,.05),(.88,.075)]; cu=[.05,.3,.7,.95]
    for j in range(3):
        (u0,t0),(u1,t1)=prof[j],prof[j+1]; nrm=np.array([t1-t0,-(u1-u0)]); nn=nrm[0]*e+nrm[1]*g
        b.poly([P(u0,t0,za),P(u1,t1,za),P(u1,t1,zb),P(u0,t0,zb)],nn/np.linalg.norm(nn),np.array([U(cu[j],.01),U(cu[j+1],.01),U(cu[j+1],.99),U(cu[j],.99)]))
    for zc,sg in ((za,1),(zb,-1)): b.poly([P(u,t,zc) for u,t in prof],np.array([0,0,float(sg)]),np.array([U(c,.005) for c in cu]))
GRN=(.105,.135,.062); YEL=(.52,.36,.02); WHT=(.55,.55,.50); DK=(.045,.040,.032); tx=[]
for d,nl,u in ((0,False,1),(180,True,-1)): tx+=[(d+u*32,1.9,"СССР",.34,nl),(d-u*24,3.5,"8К14   № 0417",.10,nl),(d+u*26,-3.0,"НЕ СТАНОВИТЬСЯ",.055,nl),(d-u*24,-1.2,"ОКИСЛИТЕЛЬ",.075,nl),(d-u*24,5.9,"ГОРЮЧЕЕ",.075,nl),(d+u*26,7.0,"ОПАСНО",.075,nl)]
def extra(H,col,dr,we,ZZ,TH,D):
    P=np.dstack([np.cos(TH)*.4+0*ZZ,np.sin(TH)*.4+0*ZZ,ZZ*.45+0*TH]); chip=ss(.30,.36,.5*noise(P,24,4,203)+.5*noise(P,6,3,204))
    for d in (45,135,225,315):
        y,k=trefoil(D(d),(ZZ-9.15)*b.K,.11); y,k=(y*chip)[...,None],(k*chip)[...,None]; col=col*(1-y)+np.array(YEL,np.float32)*y; col=col*(1-k)+.012*k
    soot=ss(-6.6,-8.0,ZZ)*.55; return H,col,dr+soot,we
b.body(BODY,z,r,L,GRN,seams=(10.6,6.35,4.6,.2,-2.2,-3.9,-7.2),longs=((-90,4.6,.2),(68,.2,-2.2),(-68,-3.9,-7.2),(112,-3.9,-7.2)),rings=RG,
  hatches=((-28,7.3,.09,.11),(208,7.3,.09,.11),(28,-2.9+1.6,.10,.15),(152,-1.3,.10,.15),(-32,-4.45,.11,.10),(212,-4.45,.11,.10),(20,-6.0,.07,.10),(160,-6.0,.07,.10),(-90,7.3,.12,.13)),
  bands=((13,11.75,YEL),(11.0,10.1,DK),(7.94,7.86,WHT),(4.52,4.46,WHT),(.10,.04,WHT)),text=tx,cg=((-24,.9,.045),(204,.9,.045)),pitch=.10,dirt=.24,rain=.46,gloss=.24,band_wear=.24,inkc=(.56,.56,.52),extra=extra,
  wear=lambda Z_,T_:.32*ss(-.80,-.97,np.sin(T_))*((np.abs(Z_-5.3)<.3)|(np.abs(Z_+3.0)<.3))+.25*ss(11.5,12.5,Z_))
b.face(NOSE,.1125,(.40,.40,.38),rain=0,dirt=.2,wear=.3); b.face(TH_,.27,(.012,.012,.012),dirt=.8,rain=0)
x0,y0,w,h=NZ; yy,xx=np.mgrid[:h,:w]; Pn=np.dstack([np.cos(xx/w*2*np.pi)*.3,np.sin(xx/w*2*np.pi)*.3,yy*.0024]); b.finish(NZ,Pn,.0009*np.abs(np.sin(xx/w*np.pi*60)).astype("f4"),.0019,.0024,np.array((.060,.052,.046),np.float32)*(1-.8*(yy/h)[...,None]),0*xx,.35+.5*(yy/h),0*xx,gloss=.4)
pl=[(a_,q) for q in (-6.55,-7.2,-7.85) for a_ in np.arange(1.0,1.46,.085)]+[(.94,q) for q in np.arange(-6.0,-8.4,-.16)]
for k in range(8): b.plate(FC(k),lo,hi,GRN,k,stiff=(-6.55,-7.2,-7.85),bolts=pl,wear=.5,dirt=.32,gloss=.24)
for i,m in enumerate(MS): b.flat(m,GRN,i,dirt=.5,mm=.001,gloss=.24)
for q in (0,1): b.flat((1040+q*130,2250,120,1830),GRN,20+q,wear=.25,dirt=.35,mm=.0032,gloss=.24)
b.save(sys.argv[1],"scud-nuclear","Missile/Scud Nuclear/model.mu",spec=.4)
