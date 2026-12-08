"""Generate an experimental dressed anatomical GLB using MakeHuman's CC0 mesh and weights.
Material zones are a first uniform prototype, not tailored garment geometry.
All joints retain hierarchy; local axes are canonical (translation-only rest).
Do not treat this as retargeted motion or production LOD.
"""
import json,struct,sys,math,hashlib
from pathlib import Path
src=Path(sys.argv[1]); out=Path(sys.argv[2]); out.parent.mkdir(parents=True,exist_ok=True)
obj=(src/"base.obj").read_text()
rig=json.loads((src/"default.mhskel").read_text())
weights=json.loads((src/"default_weights.mhw").read_text())
assert "explicitly released as CC0" in obj and rig["license"]==weights["license"]=="CC0"
vs=[]; faces=[]; group=""
for l in obj.splitlines():
    q=l.split()
    if not q:continue
    if q[0]=="v": vs.append(tuple(map(float,q[1:4])))
    elif q[0]=="g":group=q[1]
    elif q[0]=="f" and group=="body":faces.append([int(x.split("/")[0])-1 for x in q[1:]])
used=sorted({i for f in faces for i in f})
assert len(used)>10000
y0=min(vs[i][1] for i in used); height=max(vs[i][1] for i in used)-y0
scale=1.78/height
def pos(v):return (v[0]*scale,(v[1]-y0)*scale,-v[2]*scale)
bones=rig["bones"]; names=[]
def visit(n):
    if n in names:return
    p=bones[n]["parent"]
    if p:visit(p)
    names.append(n)
for n in bones:visit(n)
assert names[0]=="root" and len(names)>100 and len(names)<256
centres={}
for n in names:
    v=[vs[i] for i in rig["joints"][bones[n]["head"]]]
    centres[n]=pos(tuple(sum(p[k] for p in v)/len(v) for k in range(3)))
influences={i:[] for i in used}
for n,entries in weights["weights"].items():
    if n not in bones:continue
    for i,w in entries:
        if i in influences and w>0: influences[i].append((w,names.index(n)))
assert all(influences.values()),sum(not w for w in influences.values())
joint=[]; weight=[]; pts=[]; norm=[[0.,0.,0.] for i in used]
lookup={i:j for j,i in enumerate(used)}
for i in used:
    pts.append(pos(vs[i]))
    w=sorted(influences[i],reverse=True)[:4]
    total=sum(a for a,b in w)
    joint.extend([b for a,b in w]+[0]*(4-len(w)))
    weight.extend([a/total for a,b in w]+[0.]*(4-len(w)))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(v):
    length=math.sqrt(sum(x*x for x in v))
    return tuple(x/length for x in v) if length>1e-12 else (0,1,0)
# Reverse face order for reflected Z. Uniform is opaque and covers torso/hips.
zones=[[],[],[],[],[]]
for face in faces:
    for k in range(1,len(face)-1):
        ids=[lookup[face[0]],lookup[face[k+1]],lookup[face[k]]]
        p=[pts[i] for i in ids]
        normal=cross(sub(p[1],p[0]),sub(p[2],p[0]))
        for i in ids:
            for a in range(3):norm[i][a]+=normal[a]
        x,y,z=(sum(q[a] for q in p)/3 for a in range(3))
        # Loose visual boundaries, with full shorts coverage; no club marks.
        zone=4 if y<.105 else 3 if y<.40 else 2 if y<.94 else 1 if y<1.49 and abs(x)<.30 else 0
        zones[zone].extend(ids)
norm=[unit(v) for v in norm]
flat=lambda a:[x for p in a for x in p]
buf=bytearray();views=[];access=[]
def add(values,fmt,ctype,typ,count,**extra):
    while len(buf)%4:buf.append(0)
    offset=len(buf)
    buf.extend(struct.pack("<"+fmt*len(values),*values))
    views.append({"buffer":0,"byteOffset":offset,"byteLength":len(buf)-offset})
    access.append(dict(bufferView=len(views)-1,componentType=ctype,type=typ,count=count,**extra))
    return len(access)-1
attrs={"POSITION":add(flat(pts),"f",5126,"VEC3",len(pts),min=[min(p[k] for p in pts) for k in range(3)],max=[max(p[k] for p in pts) for k in range(3)]),"NORMAL":add(flat(norm),"f",5126,"VEC3",len(pts)),"JOINTS_0":add(joint,"H",5123,"VEC4",len(pts)),"WEIGHTS_0":add(weight,"f",5126,"VEC4",len(pts))}
nodes=[]
ib=[]
for n in names:
    x,y,z=centres[n]
    parent=bones[n]["parent"]
    t=sub(centres[n],centres[parent]) if parent else (x,y,z)
    node={"name":n,"translation":t}
    children=[j for j,b in enumerate(names) if bones[b]["parent"]==n]
    if children:node["children"]=children
    nodes.append(node)
    ib.extend([1,0,0,0,0,1,0,0,0,0,1,0,-x,-y,-z,1])
inv=add(ib,"f",5126,"MAT4",len(names))
nodes.append({"name":"AthleteUniformPrototype","mesh":0,"skin":0})
colors=[(.40,.24,.15,1),(.04,.15,.36,1),(.03,.045,.08,1),(.09,.20,.39,1),(.035,.035,.04,1)]
materials=[{"name":n,"doubleSided":True,"pbrMetallicRoughness":{"baseColorFactor":c,"metallicFactor":0,"roughnessFactor":.85}} for n,c in zip(["skin","jersey","shorts","socks","boots"],colors)]
primitives=[]
for k,ids in enumerate(zones):
    if ids:primitives.append({"attributes":attrs,"indices":add(ids,"I",5125,"SCALAR",len(ids)),"material":k})
while len(buf)%4:buf.append(0)
g={"asset":{"version":"2.0","generator":"Quadra90 anatomical lab"},"scene":0,"scenes":[{"nodes":[0,len(names)]}],"nodes":nodes,"skins":[{"joints":list(range(len(names))),"inverseBindMatrices":inv,"skeleton":0}],"meshes":[{"primitives":primitives}],"materials":materials,"accessors":access,"bufferViews":views,"buffers":[{"byteLength":len(buf)}]}
raw=json.dumps(g,separators=(",",":")).encode();raw+=b" "*((-len(raw))%4)
out.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(raw)+len(buf))+struct.pack("<II",len(raw),0x4e4f534a)+raw+struct.pack("<II",len(buf),0x004e4942)+buf)
report={"source_revision":"a8bc2d54ff0ac92e78ff71431b1023eda42bf482","source_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in src.iterdir() if p.is_file()},"license":"CC0","vertices":len(pts),"triangles":sum(map(len,zones))//3,"bones":len(names),"height_m":1.78,"uniform":"material zones, not garment geometry","limitations":["no retarget yet","neutral anatomical base, not athletic morph","no production LOD"]}
out.with_suffix(".json").write_text(json.dumps(report,indent=2))
print("ANATOMY_ASSET_PASS",report)
