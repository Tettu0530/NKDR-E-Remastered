"""mirvpreview.py sheet|video out : six 150 kt ground bursts on a 2 km ring, 0.45 s apart"""
import sys, subprocess, os, numpy as np, cv2
import preview as P, build_mirv as M, mu
pw=M.b.POWER
P.SLOTS.update(flash=(pw,.3,None),shock=(pw*1.225,.3,None),blast=(pw,1.5,M.b.LIFE),debris=(pw,1.5,M.b.LIFE))
P.SETS={"mirv":(os.path.join(P.HERE,"out_mirv"),dict(flash="mirv-flash",shock="mirv-shock",blast="mirv-blast",debris="mirv-ground"))}
load=P.load
def many(which,rng):
    out=[];tex={}
    for i in range(6):
        s,t=load(which,rng); tex.update(t); a=np.pi*2*i/6+.3
        for x in s: x["pos"]=x["pos"]+np.array([np.cos(a),np.sin(a),0])*2500; x["born"]=x["born"]+.45*i
        out+=s
    return out,tex
P.load=many
s=P.Scene("mirv",9000.)
print("systems",len(s.sys),"particles",sum(len(x["born"]) for x in s.sys))
f=lambda t:P.label(s.frame(float(t)).copy(),f"t={t:4.1f}s")
if sys.argv[1]=="sheet":
    r=[f(t) for t in (.3,2,4,6,10,20,40,65)]
    cv2.imwrite(sys.argv[2],cv2.resize(np.vstack([np.hstack(r[i:i+2]) for i in (0,2,4,6)]),None,fx=.75,fy=.75,interpolation=cv2.INTER_AREA))
else:
    ts=np.r_[np.arange(0,10,1/24),np.arange(10,72,6/24)]
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{P.W}x{P.H}","-r","24","-i","-","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",sys.argv[2]],stdin=subprocess.PIPE)
    for t in ts: ff.stdin.write(f(t).tobytes())
    ff.stdin.close(); print("exit",ff.wait(),"frames",len(ts))
