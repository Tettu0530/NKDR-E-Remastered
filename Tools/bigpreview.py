"""bigpreview.py bomb sheet|video out"""
import sys, subprocess, os, numpy as np, cv2, preview as P
bomb,mode,out=sys.argv[1:4]
Y,dist,up,eye={"bravo":(15000,26000,0,1200),"tsar":(50000,46000,4000,2500),"genie":(1.5,1500,5000,0),"w88":(12000,25000,0,1200),"scud":(50,4200,0,200),"davy":(.02,330,0,12)}[bomb]
pw=(2400*Y)**.5/219; life=min(90.,max(30.,30*pw))
P.SLOTS.update(flash=(pw,.3,None),shock=(pw*1.225,.3,None),blast=(pw,1.5,life),debris=(pw,1.5,life))
files=dict(flash=bomb+"-flash",shock=bomb+"-shock",blast=bomb+"-blast"); base=P.load
if bomb!="genie": files["debris"]=bomb+"-ground"
P.SETS={bomb:(os.path.join(P.HERE,"out_big"),files)}
def load(w,rng):
    allf=dict(files); out=[]; tex={}
    for slot in allf:
        P.SETS[w]=(P.SETS[w][0],{slot:allf[slot]}); s,t=base(w,rng); tex.update(t)
        for x in s: x["pos"]=x["pos"]+np.array([0,0,0 if slot=="debris" else up])
        out+=s
    return out,tex
P.load=load
s=P.Scene(bomb,float(dist)); s.cam=np.array([0.,-dist,eye+(up-900 if bomb=="genie" else 0)])
t=np.array([0.,0.,up+60. if bomb=="genie" else .23*dist])-s.cam; s.f=t/np.linalg.norm(t); s.u=np.cross(s.r,s.f)
if bomb=="genie":
    pj=s.project                      # high in the air: no ground to cut the sprites
    s.project=lambda p: (None,np.full(len(p),1e9),None) if (p[:,2]==0).all() else pj(p)
    bg=s.background; s.background=lambda: np.tile((np.linspace(0,1,P.H)[:,None,None]*np.array([.36,.28,.16])+np.array([.24,.44,.74])).astype(np.float32),(1,P.W,1))
print(bomb,"systems",len(s.sys),"particles",sum(len(x["born"]) for x in s.sys))
f=lambda t:P.label(s.frame(float(t)).copy(),f"{bomb} {dist/1000:g}km t={t:4.1f}s")
if mode=="sheet":
    r=[f(t) for t in ((.1,.5,1.2,2.5,5,10,18,26) if bomb=="genie" else (.5,4,8,14,24,36,52,70))]
    cv2.imwrite(out,cv2.resize(np.vstack([np.hstack(r[i:i+2]) for i in (0,2,4,6)]),None,fx=.75,fy=.75,interpolation=cv2.INTER_AREA))
else:
    ts=np.arange(0,28,1/24) if bomb=="genie" else np.r_[np.arange(0,12,1/24),np.arange(12,84,6/24)]
    ts=ts[::2] if bomb=="genie" else ts
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{P.W}x{P.H}","-r","24","-i","-","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",out],stdin=subprocess.PIPE)
    for t in ts: ff.stdin.write(f(t).tobytes())
    ff.stdin.close(); print("exit",ff.wait(),"frames",len(ts))
