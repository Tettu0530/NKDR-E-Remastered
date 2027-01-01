"""W88 re-entry vehicle, remastered: tape-wrapped carbon heat shield, metal base."""
from bomb import *
b=Bomb(2048,2048,.75,nf=2.2,bolt=(.0042,.0011),groove=(.0011,.003),under=(.10,.09,.085),bare=(.15,.145,.14))
zn=np.linspace(1.60,-.37,26); z=np.r_[zn,-.375,-.383,-.405,-.413,-.43,-.485,-.5]; r=np.r_[.048+(1.60-zn)/1.98*.447,.494,.486,.486,.5,.5,.5,.486]
BODY=(0,0,2048,1380); L=b.lathe(z,r,BODY); NOSE=(0,1396,256,256); b.disc(1.60,.048,NOSE,.05,1,2.3); BACK=(272,1396,640,640); b.disc(-.5,.486,BACK,0,-1)
CF=(.060,.056,.054); YEL=(.55,.37,.02); BLK=(.012,.012,.012)
def extra(H,col,dr,we,ZZ,TH,D):
    sl=ZZ*b.K; H=H+.00013*np.sin(2*np.pi*(sl/.0115+TH/(2*np.pi)))*(ZZ>-.37)                                         # helical wrap of the heat shield
    P=np.dstack([np.cos(TH)+0*ZZ,np.sin(TH)+0*ZZ,0*TH+ZZ*9]); col=col*(1+.55*(noise(P,1.3,3,201,(4,4,.5))-.5))[...,None]                # ply-to-ply tone changes
    alu=ss(-.400,-.408,ZZ)[...,None]; col=col*(1-alu)+np.array((.17,.175,.18),np.float32)*alu
    chip=ss(.30,.35,.5*noise(np.dstack([np.cos(TH)*.3+0*ZZ,np.sin(TH)*.3+0*ZZ,ZZ+0*TH]),26,4,203)+.5*noise(np.dstack([np.cos(TH)*.3+0*ZZ,np.sin(TH)*.3+0*ZZ,ZZ+0*TH]),7,3,204))
    for d in (90,-30,210):
        y,k=trefoil(D(d),(ZZ-.33)*b.K,.062); y,k=(y*chip)[...,None],(k*chip)[...,None]; col=col*(1-y)+np.array(YEL,np.float32)*y; col=col*(1-k)+np.array(BLK,np.float32)*k
    return H,col,dr,we*0
tx=[]
for d in (90,-30,210): tx+=[(d,-.02,"W88",.060,False),(d-11,-.02,"Mk5 RB",.020,False),(d+14,-.19,"HANDLE BY BASE ONLY",.013,False)]
b.body(BODY,z,r,L,CF,seams=(1.18,),rings=(-.457,),hatches=(),text=tx,pitch=.05,dirt=.10,rain=.10,gloss=.34,extra=extra,inkc=(.50,.50,.47))
b.face(NOSE,.048,(.035,.034,.034),rain=0,dirt=.1,wear=0,gloss=.28); b.face(BACK,.486,(.115,.118,.12),grooves=(.17,.40),bolts=((.13,12),(.30,18),(.44,36)),raised=.17,dirt=.3,wear=.2,gloss=.45)
b.save(sys.argv[1],"w88","Bomb/Thermonuclear MIRV/model.mu",spec=.4,shin=.3)
