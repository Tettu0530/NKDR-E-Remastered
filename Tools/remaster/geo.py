import sys; import os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import mufull,numpy as np
def walk(n):
    yield n
    for c in n['children']: yield from walk(c)
m=mufull.read(sys.argv[1])
for n in walk(m['root']):
    if 'mesh' not in n: continue
    v=n['mesh']['v']; f=n['mesh']['tris'][0]; print('##',n['name'],len(v))
    _,inv=np.unique(v.round(4),axis=0,return_inverse=True); inv=inv.ravel(); p=np.arange(inv.max()+1)
    def find(a):
        while p[a]!=a: p[a]=p[p[a]]; a=p[a]
        return a
    for t in f:
        a,b,c=(find(inv[i]) for i in t); p[b]=a; p[find(c)]=a
    L=np.array([find(i) for i in inv])
    for l in np.unique(L):
        q=v[L==l]; R=np.hypot(q[:,0],q[:,1]); print('part',len(q),'min',q.min(0).round(3),'max',q.max(0).round(3),'rings',[(float(z),int((abs(q[:,2]-z)<.006).sum()),float(R[abs(q[:,2]-z)<.006].min().round(3)),float(R[abs(q[:,2]-z)<.006].max().round(3))) for z in np.unique(q[:,2].round(2))][:26] if len(q)>60 else '')
