"""Castle Bravo, remastered. Keeps NKDR-E's olive body, yellow rings and wedge fins."""
from bomb import *
from scipy.interpolate import PchipInterpolator
b=Bomb(2048,4096,.75,nf=1.1,bolt=(.0085,.0030),groove=(.003,.0075),under=(.20,.065,.03))
c=np.array([(4.13,.39),(3.95,.525),(3.75,.655),(3.45,.79),(3.16,.885),(2.8,.965),(2.5,1.0)]); q=PchipInterpolator(c[::-1,0],c[::-1,1]); zn=np.linspace(4.13,2.5,26)
z=np.r_[zn,np.linspace(2.3,-5.2,14),-5.40,-5.45,-5.5]; r=np.r_[q(zn),[1.]*14,1.,.985,.94]; RG=(3.76,3.16,2.51,-1.99,-2.49); z,r=with_rings(z,r,RG,.035,.030); BODY=(0,0,2048,2880); L=b.lathe(z,r,BODY)
NOSE=(0,3440,512,512); b.disc(4.13,.39,NOSE,.131,1,3.2); BACK=(528,3440,640,640); b.disc(-5.5,.94,BACK,0,-1)
YEL=(.50,.335,.015); OD=(.085,.097,.062); z0,z1,ri,ro=-3.486,-5.486,.985,1.62; hw=lambda q:.022+.16*(z0-q)/(z0-z1); SD=lambda k:(k*172,2896,164,528); TP=lambda k:(1376+k*104,2896,96,528); BK=lambda k:(1184+(k%2)*200,3440+(k//2)*330,190,320)
bv=.014; n=2
for i in range(4):
    a=np.radians(45+90*i); e=np.array([np.cos(a),np.sin(a),0]); g=np.array([-np.sin(a),np.cos(a),0]); ez=np.array([0,0,1.]); P=lambda r_,t,q:r_*e+t*g+q*ez; slope=.16/(z0-z1)
    for sd in (1,-1):
        ch=SD(2*i+(sd<0)); U=lambda R,Z:b.uv(ch[0]+ch[2]*(.05+.88*(np.array(R)-ri)/(ro-ri)),ch[1]+ch[3]*(.05+.88*(z0-np.array(Z))/(z0-z1))); nn=sd*g+slope*ez
        b.poly([P(ri,sd*hw(z0),z0),P(ro-bv,sd*hw(z0),z0),P(ro-bv,sd*hw(z1),z1),P(ri,sd*hw(z1),z1)],nn,U([ri,ro-bv,ro-bv,ri],[z0,z0,z1,z1]))
        b.poly([P(ro-bv,sd*hw(z0),z0),P(ro,sd*(hw(z0)-bv),z0),P(ro,sd*(hw(z1)-bv),z1),P(ro-bv,sd*hw(z1),z1)],nn+e,U([ro-bv,ro,ro,ro-bv],[z0,z0,z1,z1]))
    ch=TP(i); U=lambda T,Z:b.uv(ch[0]+ch[2]*(.5+.44*np.array(T)/.182),ch[1]+ch[3]*(.05+.88*(z0-np.array(Z))/(z0-z1))); h0,h1=hw(z0)-bv,hw(z1)-bv; b.poly([P(ro,-h0,z0),P(ro,h0,z0),P(ro,h1,z1),P(ro,-h1,z1)],e,U([-h0,h0,h1,-h1],[z0,z0,z1,z1]))
    ch=BK(i); U=lambda R,T:b.uv(ch[0]+ch[2]*(.5+.44*np.array(T)/.182),ch[1]+ch[3]*(.05+.88*(np.array(R)-ri)/(ro-ri)))
    for zq,s_ in ((z0,1),(z1,-1)): h=hw(zq); R_=[ri,ro-bv,ro,ro,ro-bv,ri]; T_=[-h,-h,-h+bv,h-bv,h,h]; b.poly([P(x,t,zq) for x,t in zip(R_,T_)],s_*ez,U(R_,T_))
MS=[(1600+(i%2)*200,3440+(i//2)*200,190,190) for i in range(4)]; X,Y,Z=np.eye(3)
for i,zc in enumerate((.62,-.62)): b.box((0,1.0,zc),(X,Y,Z),(.17,.022,.13),MS[i]); b.lug(zc,1.02,.065,.021,MS[2+i])
tx=[]
for d,nl,u in ((0,False,1),(180,True,-1)): tx+=[(d+u*30,.15,"CASTLE BRAVO",.19,nl),(d+u*9,.15,"15 MT   THERMONUCLEAR",.075,nl),(d-u*16,1.65,"DO NOT ROLL",.045,nl),(d-u*26,1.65,"GROSS WT 23500 LB",.027,nl),(d+u*12,-2.24,"CAUTION",.06,nl),(d+u*58,1.65,"HOIST POINT",.042,nl),(d-u*8,-4.3,"SERIAL NO. 0001",.05,nl)]
yr=[(q+.036,q-.036,YEL) for q in RG]
b.body(BODY,z,r,L,OD,seams=(3.48,2.0,1.3,-1.0,-3.3,-4.9),longs=((20,2.0,1.3),(160,2.0,1.3),(-90,1.3,-1.0),(78,-1.0,-3.3),(-15,-1.0,-3.3),(195,-1.0,-3.3),(0,-3.3,-4.9),(180,-3.3,-4.9)),rings=RG,
  hatches=((-10,.02,.16,.24),(190,.02,.16,.24),(28,-1.5,.13,.17),(152,-1.5,.13,.17),(-90,1.65,.2,.22),(0,2.87,.09,.09),(180,2.87,.09,.09),(0,-2.9,.15,.13),(180,-2.9,.15,.13)),bands=[(9,3.98,YEL)]+yr,text=tx,cg=((-32,-.62,.04),(212,-.62,.04)),dirt=.18,rain=.40,gloss=.24,band_wear=.20,inkc=(.46,.34,.06),
  wear=lambda Z_,T_:.30*ss(-.80,-.97,np.sin(T_))*((np.abs(Z_-1.2)<.2)|(np.abs(Z_+1.5)<.2))+.22*ss(3.4,4.1,Z_)+.12)
b.face(NOSE,.39,YEL,grooves=(.2,),bolts=((.16,12),(.30,24)),raised=.2,wear=.35,dirt=.22); b.face(BACK,.94,OD,grooves=(.35,.72),bolts=((.30,16),(.40,24),(.67,40),(.83,40)),raised=.35,dirt=.5)
for k in range(8):
    b.plate(SD(k),(ri,z1),(ro,z0),YEL,k,stiff=(-4.0,-4.6,-5.2),bolts=[(a,q) for q in (-4.0,-4.6,-5.2) for a in np.arange(1.06,1.58,.075)]+[(1.03,q) for q in np.arange(-3.6,-5.4,-.1)],wear=.5,dirt=.26)
for k in range(4): b.flat(TP(k),YEL,30+k,wear=.30,dirt=.3,gloss=.28); b.flat(BK(k),YEL,40+k,wear=.30,dirt=.45,gloss=.26); b.flat(MS[k],(.13,.135,.125),50+k,wear=.4)
b.save(sys.argv[1],"castle-bravo","Bomb/Castle Bravo/model.mu")
