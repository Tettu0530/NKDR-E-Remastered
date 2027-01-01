"""B-83, remastered."""
from bomb import *
from scipy.interpolate import PchipInterpolator
b=Bomb(2048,2048,1,nf=2,bolt=(.0042,.0011),groove=(.0011,.0032),under=(.30,.29,.25),bare=(.42,.42,.42))
c=np.array([(1.60,.0245),(1.5215,.053),(1.38,.0935),(1.2325,.1285),(1.07,.158),(.918,.1735),(.84,.175)]); q=PchipInterpolator(c[::-1,0],c[::-1,1])
z=np.r_[np.linspace(1.60,.84,24),np.linspace(.7,-1.60,8),-1.745,-1.755,-1.772,-1.785]; r=np.r_[q(np.linspace(1.60,.84,24)),[.175]*8,.175,.1745,.166,.1535]
RG=(-.62,-1.30); z,r=with_rings(z,r,RG,.012,.0025); BODY=(0,0,1024,2048); L=b.lathe(z,r,BODY,seg=80)
NOSE=(1040,0,256,256); b.disc(1.60,.0245,NOSE,.040,1,2.4,seg=80); BACK=(1312,0,512,512); b.disc(-1.785,.1535,BACK,.006,-1,seg=80)
fin=[(.172,-1.345),(.195,-1.352),(.289,-1.50),(.289,-1.802),(.222,-1.802),(.172,-1.752)]; FC=lambda k:(1040+k%4*250,528+k//4*420,240,410)
for i in range(4): lo,hi=b.fin(np.radians(45+90*i),fin,.0065,(FC(2*i),FC(2*i+1)),.007)
MS=[(1040+i*130,1384,120,120) for i in range(4)]; X,Y,Z=np.eye(3)
for i,zc in enumerate((.03,-.73)): b.box((0,.174,zc),(X,Y,Z),(.024,.005,.045),MS[i]); b.lug(zc,.178,.017,.0055,MS[2+i])
GREY=(.40,.41,.41); NOSEC=(.055,.058,.062); S=[(0,False,1),(180,True,-1)]; tx=[]
for d,nl,u in S: tx+=[(d+u*22,.30,"B83",.085,nl),(d-u*16,.30,"MOD 1  1.2 MT",.030,nl),(d-u*38,.30,"SER 0083-K",.022,nl),(d+u*26,-.96,"HOIST HERE",.020,nl),(d-u*12,-1.05,"NO STEP",.030,nl),(d+u*10,-1.52,"PARACHUTE",.020,nl) if 0 else (d+u*10,-1.44,"CHUTE PACK",.022,nl),(d-u*20,.655,"DO NOT DROP",.022,nl)]
b.body(BODY,z,r,L,GREY,seams=(1.18,.86,-.30,-.98,-1.70),longs=((-90,.86,-.30),(60,-.30,-.98),(-60,-.30,-.98),(120,-.98,-1.70),(-35,-.98,-1.70)),rings=RG,hatches=((8,.02,.045,.075),(172,.02,.045,.075),(-90,.52,.06,.09),(14,-.50,.035,.05),(166,-.50,.035,.05),(-90,-.80,.05,.08)),
  bands=((9,1.18,NOSEC),(.80,.765,(.50,.35,.02)),(-1.02,-1.055,(.36,.03,.02))),text=tx,cg=((-3,-.13,.016),(183,-.13,.016)),pitch=.042,dirt=.20,rain=.36,gloss=.38,band_wear=.16,
  wear=lambda Z_,T_:.34*ss(1.35,1.6,Z_)+.30*ss(-.85,-.98,np.sin(T_))*((np.abs(Z_-.3)<.05)|(np.abs(Z_+1.15)<.05))+.25*ss(.99,1,np.sin(T_))*((np.abs(Z_-.03)<.08)|(np.abs(Z_+.73)<.08)))
b.face(NOSE,.0245,NOSEC,wear=.4,dirt=.2,rain=0); b.face(BACK,.1535,(.13,.135,.13),grooves=(.06,.125),bolts=((.045,8),(.138,24)),raised=.06,dirt=.45)
pl=[(a,c_) for c_ in (-1.47,-1.60,-1.74) for a in np.arange(.195,.282,.022) if c_<-1.5 or a<.245]
for k in range(8): b.plate(FC(k),lo,hi,GREY,k,stiff=(-1.60,),bolts=pl,wear=.5,gloss=.36)
for i,m in enumerate(MS): b.flat(m,(.15,.155,.15),i,wear=.45,mm=.0006)
b.save(sys.argv[1],"b83-bomb","Bomb/B-83 Nuclear/model.mu")
