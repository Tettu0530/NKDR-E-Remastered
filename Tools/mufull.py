"""Reader (v1-5) / writer (v5) for KSP .mu files with meshes, colliders and materials (no animation/skin/particles)."""
import struct, sys, numpy as np
from mu import _Reader, _string, FIELDS
OLD={1:"KSP/Diffuse",2:"KSP/Specular",3:"KSP/Bumped",4:"KSP/Bumped Specular",5:"KSP/Emissive/Diffuse",6:"KSP/Emissive/Specular",7:"KSP/Emissive/Bumped Specular"}
OLDP={1:"t",2:"tcf",3:"tt",4:"ttcf",5:"ttc",6:"tcftc",7:"ttcftc"}
def mesh(r):
    assert r.get("i")==13; n,s=r.get("i"),r.get("i"); m=dict(tris=[])
    while True:
        k=r.get("i")
        if k==22: return m
        if k==19: c=r.get("i"); m["tris"].append(np.frombuffer(r.d,"<i4",c,r.p).reshape(-1,3)); r.p+=4*c; continue
        name,w={14:("v",3),15:("uv",2),16:("uv2",2),17:("n",3),18:("t",4)}[k]
        m[name]=np.frombuffer(r.d,"<f4",n*w,r.p).reshape(-1,w); r.p+=4*n*w
def read(path):
    r=_Reader(open(path,"rb").read()); assert r.get("i")==76543; V=r.get("i"); M=dict(version=V,name=r.string(),mats=[],tex=[])
    def tex(): return (r.get("i"),r.get("2f"),r.get("2f"))
    def node():
        n=dict(name=r.string(),pos=r.get("3f"),rot=r.get("4f"),scale=r.get("3f"),children=[])
        while r.p<len(r.d):
            k=r.get("i")
            if k==0: n["children"].append(node())
            elif k==1: return n
            elif k==3: n["col"]=("mesh",r.get("?"),mesh(r))
            elif k==25: r.get("?"); n["col"]=("mesh",r.get("?"),mesh(r))
            elif k==6: n["col"]=("box",r.get("3f"),r.get("3f"))
            elif k==28: r.get("?"); n["col"]=("box",r.get("3f"),r.get("3f"))
            elif k==4: n["col"]=("sphere",r.get("f"),r.get("3f"))
            elif k==26: r.get("?"); n["col"]=("sphere",r.get("f"),r.get("3f"))
            elif k==5: n["col"]=("capsule",r.get("f"),r.get("i"),r.get("3f"))
            elif k==27: r.get("?"); n["col"]=("capsule",r.get("f"),r.get("f"),r.get("i"),r.get("3f"))
            elif k==31: n["emitter"]={a:r.get(c) for a,c in FIELDS}
            elif k==7: n["mesh"]=mesh(r)
            elif k==8:
                n["shadow"]=(r.get("?"),r.get("?")) if V>=1 else (True,True); n["mat"]=[r.get("i") for _ in range(r.get("i"))]
            elif k==24: n["tag"]=(r.string(),r.get("i"))
            elif k==10:
                for _ in range(r.get("i")):
                    nm=r.string()
                    if V>=4:
                        sh=r.string(); P=[]
                        for _ in range(r.get("i")):
                            a,t=r.string(),r.get("i"); P.append((a,t,tex() if t==4 else r.get("4f") if t<2 else r.get("f")))
                    else:
                        t=r.get("i"); sh=OLD[t]; P=[(c,tex() if c=="t" else r.get("4f") if c=="c" else r.get("f")) for c in OLDP[t]]
                    M["mats"].append((nm,sh,P))
            elif k==12: M["tex"]+=[(r.string(),r.get("i")) for _ in range(r.get("i"))]
            else: raise ValueError(f"entry {k} at {r.p}")
        return n
    M["root"]=node(); assert r.p==len(r.d); return M
def write(M,path):
    o=bytearray(struct.pack("<ii",76543,5)+_string(M["name"]))
    def put(c,*v): o.extend(struct.pack("<"+c,*v))
    def wm(m):
        put("iii",13,len(m["v"]),len(m["tris"]))
        for k,c in ((14,"v"),(15,"uv"),(17,"n"),(18,"t")):
            if m.get(c) is not None: put("i",k); o.extend(np.asarray(m[c],"<f4").tobytes())
        for t in m["tris"]: put("ii",19,t.size); o.extend(np.asarray(t,"<i4").tobytes())
        put("i",22)
    def node(n):
        o.extend(_string(n["name"])); put("3f",*n["pos"]); put("4f",*n["rot"]); put("3f",*n["scale"])
        t=n.get("tag",("Untagged",0)); put("i",24); o.extend(_string(t[0])); put("i",t[1])
        if "col" in n:
            c=n["col"]
            if c[0]=="mesh": put("i??",25,False,c[1]); wm(c[2])
            elif c[0]=="sphere": put("i?f3f",26,False,c[1],*c[2])
            elif c[0]=="capsule": assert len(c)==5; put("i?ffi3f",27,False,c[1],c[2],c[3],*c[4])
            else: put("i?",28,False); put("3f",*c[1]); put("3f",*c[2])
        if "mesh" in n: put("i",7); wm(n["mesh"])
        if "mat" in n: put("i??i",8,*n.get("shadow",(True,True)),len(n["mat"])); put(f"{len(n['mat'])}i",*n["mat"])
        if "emitter" in n:
            put("i",31)
            for k,c in FIELDS: v=n["emitter"][k]; put(c,*(v if isinstance(v,(tuple,list)) else (v,)))
        for c in n["children"]: put("i",0); node(c); put("i",1)
    node(M["root"]); put("ii",10,len(M["mats"]))
    for nm,sh,P in M["mats"]:
        o.extend(_string(nm)+_string(sh)); put("i",len(P))
        for a,t,v in P:
            o.extend(_string(a)); put("i",t)
            if t==4: put("i2f2f",v[0],*v[1],*v[2])
            else: put("4f" if t<2 else "f",*(v if t<2 else (v,)))
    put("ii",12,len(M["tex"]))
    for a,t in M["tex"]: o.extend(_string(a)); put("i",t)
    open(path,"wb").write(o)
def show(M):
    print("v",M["version"],M["name"],M["mats"],M["tex"])
    def s(n,d):
        e=[("emitter",n["emitter"]["material"])] if "emitter" in n else []
        for k in ("mesh","col"):
            if k in n:
                m=n[k] if k=="mesh" else n[k][2] if n[k][0]=="mesh" else n[k]
                e.append((k,n[k][:2] if k=="col" else "") + ((len(m["v"]),sum(len(t) for t in m["tris"]),m["v"].min(0).round(3).tolist(),m["v"].max(0).round(3).tolist()) if isinstance(m,dict) else (m,)))
        print("  "*d,n["name"],"pos",np.round(n["pos"],3),"rot",np.round(n["rot"],3),"scale",np.round(n["scale"],3),n.get("tag"),n.get("mat"),e)
        for c in n["children"]: s(c,d+1)
    s(M["root"],1)
if __name__=="__main__":
    for p in sys.argv[1:]: show(read(p))
