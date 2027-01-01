"""Prints node names and mesh bounds of a .mu by scanning for mesh blocks (read-only)."""
import sys, struct, numpy as np
d=open(sys.argv[1],'rb').read(); I=lambda o:struct.unpack_from('<i',d,o)[0]
print('magic',I(0),'version',I(4),'size',len(d))
o=8
while o<len(d)-16:
    if I(o)==13 and 0<I(o+4)<70000 and 0<I(o+8)<32 and I(o+12)==14:
        n=I(o+4); v=np.frombuffer(d,'<f4',n*3,o+16).reshape(-1,3)
        print('mesh @',o,'verts',n,'submeshes',I(o+8),'min',v.min(0).round(3),'max',v.max(0).round(3))
        for z0,z1 in zip(np.linspace(v[:,2].min(),v[:,2].max(),6)[:-1],np.linspace(v[:,2].min(),v[:,2].max(),6)[1:]):
            s=v[(v[:,2]>=z0-1e-4)&(v[:,2]<=z1+1e-4)]; print('   z %.2f..%.2f r %.3f'%(z0,z1,np.hypot(s[:,0],s[:,1]).max() if len(s) else 0))
        o+=16+n*12
    else: o+=1
import re
print([ (m.start(),m.group().decode()) for m in re.finditer(rb'[A-Za-z][\w \-./]{3,40}',d) if m.start()<600 or m.start()>len(d)-900][:60])
