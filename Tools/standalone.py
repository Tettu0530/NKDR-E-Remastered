"""Writes full part definitions for the remastered weapons, loaded only when NKDR-E is absent, and checks them
against the patched parts the game last loaded (ModuleManager.ConfigCache)."""
import os,re,glob,sys
GD="C:/Program Files (x86)/Steam/steamapps/common/Kerbal Space Program/GameData/"
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"stage-remaster/nkdr-remastered/standalone")
SRC={"b83":("Bomb/B-83 Nuclear","b83/b83-bomb","b83"),"bravo":("Bomb/Castle Bravo","bravo/castle-bravo","bravo"),"tsar":("Bomb/Tsar Bomba","tsar/tsar-bomba","tsar"),
     "w88":("Bomb/Thermonuclear MIRV","w88/w88","w88"),"scud":("Missile/Scud Nuclear","scud/scud-nuclear","scud"),"davy":("Missile/Davy Crockett Warhead","davy/davy-crockett","davy")}
def parse(text):
    """Node = [name, [(key, value) | Node]]"""
    root=["",[]]; st=[root]; last=None
    for l in text.replace("\r","").split("\n"):
        l=l.split("//")[0]
        for tok in re.findall(r"[{}]|[^{}]+",l):
            tok=tok.strip()
            if not tok: continue
            if tok=="{": n=[last,[]]; st[-1][1].append(n); st.append(n); last=None
            elif tok=="}":
                if len(st)>1: st.pop()
            elif "=" in tok: k,v=tok.split("=",1); st[-1][1].append((k.strip(),v.strip()))
            else: last=tok
    return root
nodes=lambda n,name=None:[c for c in n[1] if isinstance(c,list) and (name is None or c[0]==name)]
get=lambda n,k:next((v for a in n[1] if isinstance(a,tuple) for kk,v in [a] if kk==k),None)
def setv(n,k,v):
    for i,a in enumerate(n[1]):
        if isinstance(a,tuple) and a[0]==k: n[1][i]=(k,v); return
    n[1].append((k,v))
def dump(n,d=0):
    p="    "*d; s=f"{p}{n[0]}\n{p}{{\n"
    for c in n[1]: s+=dump(c,d+1) if isinstance(c,list) else f"{p}    {c[0]} = {c[1]}\n"
    return s+p+"}\n"
def build(k):
    d,model,fx=SRC[k]; part=nodes(parse(open(glob.glob(glob.escape(GD+"NKDR/parts/"+d)+"/*.cfg")[0],encoding="utf-8-sig").read()),"PART")[0]
    part[1]=[c for c in part[1] if not(isinstance(c,tuple) and c[0]=="mesh")]; i=next(i for i,c in enumerate(part[1]) if isinstance(c,tuple) and c[0]=="rescaleFactor"); part[1].insert(i,["MODEL",[("model","nkdr-remastered/"+model)]])
    ml=next(m for m in nodes(part,"MODULE") if get(m,"name")=="MissileLauncher"); ml[1]=[c for c in ml[1] if not(isinstance(c,tuple) and c[1].startswith("NKDR/"))]     # fall back to BDArmory's default
    for m in nodes(ml,"MODULE"): ml[1].remove(m); part[1].append(m)                                         # the Tsar's misplaced warhead
    nk=next(m for m in nodes(part,"MODULE") if get(m,"name")=="BDModuleNuke")
    for s,e in (("flash",fx+"-flash"),("shock",fx+"-shock"),("blast",fx+"-blast"),("plume","b83-empty"),("debris",fx+"-ground")): setv(nk,s+"ModelPath","nuke-fx/b83/"+e)
    if k=="tsar": part[1].append(["MODULE",[("name","ModuleNukeFuse"),("byHeight","true"),("burstHeight","4000")]])
    return part
def check(part,cache):
    n=get(part,"name"); g=next(p for p in cache if (get(p,"name") or "").replace("_",".")==n.replace("_",".")); bad=[]
    def cmp(a,b,w):
        for c in a[1]:
            if isinstance(c,tuple) and get(b,c[0])!=c[1]: bad.append((w,c[0],c[1],get(b,c[0])))
        for c in b[1]:
            if isinstance(c,tuple) and get(a,c[0]) is None: bad.append((w,c[0],None,c[1]))
    cmp(part,g,"PART"); gm={get(m,"name"):m for m in nodes(g,"MODULE")}
    for m in nodes(part,"MODULE"): cmp(m,gm[get(m,"name")],get(m,"name")) if get(m,"name") in gm else bad.append(("missing module",get(m,"name")))
    cmp(nodes(part,"MODEL")[0],nodes(g,"MODEL")[0],"MODEL"); return n,bad,[x for x in gm if x not in [get(m,"name") for m in nodes(part,"MODULE")]]
os.makedirs(OUT,exist_ok=True); cache=[]
def walk(n):
    for c in nodes(n):
        if c[0]=="PART": cache.append(c)
        else: walk(c)
walk(parse(open(GD+"ModuleManager.ConfigCache",encoding="utf-8").read())); print("cached parts",len(cache))
for k in SRC:
    p=build(k); q=["PART:NEEDS[!NKDR,BDArmory]",p[1]]; t="// Used only when NKDR-E is not installed. Part definition by Harpwner and the NKDR-E authors (CC BY-SA 4.0);\n// changed: model, explosion effects"+(", warhead moved out of MissileLauncher, burst altitude" if k=="tsar" else "")+".\n"+dump(q)
    open(f"{OUT}/{k}.cfg","w",encoding="utf-8",newline="\n").write(t); assert dump(parse(t)[1][0])==dump(q) and "NKDR/" not in t
    n,bad,extra=check(p,cache); print("==",n,"differences:",bad,"| modules other mods add:",extra)
