"""Every shader and picture used by the packed map must exist, in the pk3 or in pak0: the engine shows a black picture with an orange frame otherwise."""
import re,struct,sys,zipfile
from pathlib import Path
z=zipfile.ZipFile(sys.argv[1]);own=set(n.lower() for n in z.namelist())
base=set();shd=set()
def shaders(t):
    t=re.sub(r'//[^\n]*','',t);dep=0;prev='';out={}
    for l in t.splitlines():
        l=l.strip()
        if l=='{':
            dep+=1
            if dep==1: cur=prev.lower();out[cur]=[]
        elif l=='}': dep-=1
        elif l:
            if dep==0: prev=l.split()[0]
            else: out[cur].append(l)
    return out
S={}
for p in('pak0','pak1','pak2'):
    b=zipfile.ZipFile(Path(__file__).resolve().parents[1] / f'_tools/etlegacy/etmain/{p}.pk3');base|=set(n.lower() for n in b.namelist())
    for n in b.namelist():
        if n.endswith('.shader'): S.update({k:None for k in shaders(b.read(n).decode('latin1'))})
O={}
for n in own:
    if n.endswith('.shader'): O.update(shaders(z.read(n).decode('latin1')))
allf=own|base
def pic(n):
    n=n.lower();s=re.sub(r'\.(tga|jpg|png)$','',n);return any(s+e in allf for e in('.tga','.jpg','.png'))
bad=set()
for k,ls in O.items():
    for l in ls:
        w=l.split();c=w[0].lower()
        if c in('map','clampmap','animmap','clampanimmap'):
            for q in(w[1:2] if 'anim' not in c else w[2:]):
                if q[0] not in'$*' and not pic(q): bad.add((k,q))
            if 'anim' in c and len(w)-2>16: bad.add((k,'too many frames',len(w)-2))
def used(n,by):
    s=re.sub(r'\.(tga|jpg)$','',n.lower())
    if s in O or s in S or pic(s) or s in('','noshader'): return
    bad.add((by,n))
d=z.read('maps/wf_falkenstein.bsp');o,l=struct.unpack_from('<2i',d,8+8)
for i in range(o,o+l,72): used(d[i:i+64].split(b'\0')[0].decode(),'bsp')
o,l=struct.unpack_from('<2i',d,8);ents=d[o:o+l].decode('latin1');M=set(re.findall(r'"model2?" "([^"*]+\.md3)"',ents))
for m in M:
    if m.lower() not in own:
        if m.lower() not in base and 'misc_model' not in ents: bad.add(('model',m))
        continue
    e=z.read(m);o=struct.unpack_from('<i',e,100)[0]
    for _ in range(struct.unpack_from('<i',e,84)[0]):
        k,a,end=struct.unpack_from('<i',e,o+76)[0],struct.unpack_from('<i',e,o+92)[0],struct.unpack_from('<i',e,o+104)[0]
        for q in range(k): used(e[o+a+68*q:o+a+68*q+64].split(b'\0')[0].decode(),m)
        o+=end
# skins: the file itself and the shader of every line
skins=set(re.findall(r'"skin" "([^"]+)"',ents))
for n in skins:
    if n.lower() in base: continue
    if n.lower() not in own: bad.add(('skin',n)); continue
    for l in z.read(next(q for q in z.namelist() if q.lower()==n.lower())).decode('latin1').splitlines():
        if ',' in l: used(l.split(',',1)[1].strip(),n)
# names longer than 63 characters are cut by the engine; sounds of the speaker script and the map script must exist
for n in z.namelist():
    if len(n)>63 and not n.startswith(('docs/',)): bad.add(('path too long',n))
snd={n for n in z.namelist() if n.lower().endswith('.wav')}
for n in z.namelist():
    if n.endswith(('.sps','.script')):
        for q in re.findall(r'sound/[\w/.-]+\.wav',z.read(n).decode('latin1')):
            if q not in snd and q.lower() not in base: bad.add((n,q))
for a in sorted(map(str,bad)): print('MISSING',a)
print("checked", len(O), "shaders", len(M), "models", len(skins), "skins", len(bad), "missing")
sys.exit(bool(bad))
