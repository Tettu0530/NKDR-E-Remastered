"""M388 Davy Crockett round, remastered."""
from bomb import *
from scipy.interpolate import PchipInterpolator
b=Bomb(2048,2048,1,nf=3,bolt=(.0032,.0010),groove=(.0010,.0026),under=(.30,.28,.16))
c=np.array([(4.13,.446),(4.03,.682),(3.89,.853),(3.74,.959),(3.61,1.0)]); q=PchipInterpolator(c[::-1,0],c[::-1,1]); zn=np.linspace(4.13,3.61,14); zc=np.linspace(2.05,.07,10); z=np.r_[zn,np.linspace(3.3,2.2,5),zc,.05,.03,.01,-.45,-.49,-.55,-.60,-.617]; r=np.r_[q(zn),[1.]*5,.434+(zc-.07)*.566/1.98,.40,.33,.248,.248,.248,.232,.171,.12]
z,r=with_rings(z[:-7],r[:-7],(2.83,),.045,.010)[0],with_rings(z[:-7],r[:-7],(2.83,),.045,.010)[1]; z=np.r_[z,.03,.01,-.45,-.49,-.55,-.60,-.617]; r=np.r_[r,.33,.248,.248,.248,.232,.171,.12]; z,r=z*.25,r*.25
BODY=(0,0,2048,1380); L=b.lathe(z,r,BODY); NOSE=(0,1396,512,512); b.disc(4.13*.25,.446*.25,NOSE,.0175,1,2.4); BACK=(528,1396,200,200); b.disc(-.617*.25,.03,BACK,0,-1)
fin=np.array([(.60,.84),(.70,.80),(1.17,.45),(1.188,.41),(1.188,-.09),(1.165,-.111),(.637,-.111),(.40,.09)])*.25; FC=lambda k:(744+k%4*320,1396+k//4*320,310,310)
for i in range(4): lo,hi=b.fin(np.radians(90*i),fin,.0035,(FC(2*i),FC(2*i+1)),.004)
OD=(.082,.094,.050); YEL=(.56,.39,.03); ALU=(.34,.345,.345); tx=[]
for d in (45,135,-45,-135): tx+=[(d,.617,"PROJECTILE, ATOMIC",.0135,False),(d-7,.617,"279MM  M388",.019,False)]
def extra(H,col,dr,we,ZZ,TH,D):
    P=np.dstack([np.cos(TH)*.25+0*ZZ,np.sin(TH)*.25+0*ZZ,ZZ+0*TH]); chip=ss(.30,.36,.5*noise(P,30,4,203)+.5*noise(P,8,3,204))
    for d in (22,112,202,292):
        y,k=trefoil(D(d+45),(ZZ-.40)*1,.036); y,k=(y*chip)[...,None],(k*chip)[...,None]; col=col*(1-y)+np.array(YEL,np.float32)*y; col=col*(1-k)+.012*k
    m=ss(.012,.006,ZZ)[...,None]; col=col*(1-m)+np.array(ALU,np.float32)*m; return H,col,dr,we
b.body(BODY,z,r,L,OD,seams=(.88,.53,.20),longs=((0,.53,.20),(180,.53,.20)),rings=(2.83*.25,),hatches=((90,.80,.030,.036),(0,.80,.022,.022),(180,.80,.022,.022)),bands=((.925,.94,YEL),),text=tx,pitch=.045,dirt=.20,rain=.30,gloss=.26,band_wear=.2,inkc=(.56,.40,.05),extra=extra,wear=lambda Z_,T_:.22*(np.abs(Z_-.71)<.02)+.15)
b.face(NOSE,.446*.25,OD,grooves=(.055,),bolts=((.045,6),(.085,16)),raised=.055,wear=.35,dirt=.25); b.face(BACK,.03,ALU,rain=0,gloss=.5)
pl=[(a_*.25,.02) for a_ in (.75,.85,.95,1.05)]
for k in range(8): b.plate(FC(k),lo,hi,OD,k,bolts=pl,wear=.5,dirt=.28,gloss=.26)
b.save(sys.argv[1],"davy-crockett","Missile/Davy Crockett Warhead/model.mu",spec=.4)
