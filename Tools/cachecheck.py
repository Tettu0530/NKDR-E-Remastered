"""Parses ModuleManager.ConfigCache and prints, for each nuke part, where BDModuleNuke sits and which effect it uses."""
import re
K="C:/Program Files (x86)/Steam/steamapps/common/Kerbal Space Program/GameData/ModuleManager.ConfigCache"
root=("root",[],[]); st=[root]; prev=None
for l in open(K,encoding='utf-8-sig',errors='replace'):
    l=l.strip()
    if l=='{': n=(prev,[],[]); st[-1][2].append(n); st.append(n)
    elif l=='}': st.pop()
    elif ' = ' in l or l.endswith('='): k,_,v=l.partition('='); st[-1][1].append((k.strip(),v.strip()))
    prev=l
def walk(n,path):
    for c in n[2]:
        nm=dict(c[1]).get('name')
        p=path+[c]
        if c[0]=='MODULE' and nm=='BDModuleNuke':
            part=[dict(x[1]).get('name') for x in p if x[0]=='PART']; d=dict(c[1])
            print(part, 'NESTED in '+dict(p[-2][1]).get('name') if p[-2][0]=='MODULE' else 'ok', d['yield'],'kt',[d[k].split('/')[-1] for k in ('flashModelPath','blastModelPath','debrisModelPath')],
                  'fuse' if any(dict(x[1]).get('name')=='ModuleNukeFuse' for x in [q for q in p if q[0]=='PART'][0][2]) else '')
        walk(c,p)
walk(root,[])
