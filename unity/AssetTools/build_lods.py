"""Experimental, deterministic skinned-mesh vertex clustering.
No source or animation modification; material seam vertices remain individually pinned.
Not a topology-preserving decimator or a visual acceptance test.
"""
import sys,json,struct,math,copy
from collections import defaultdict
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
raw=src.read_bytes()
magic,version,total,n,kind=struct.unpack_from("<4sIIII",raw)
assert (magic,version,total,kind)==(b"glTF",2,len(raw),0x4e4f534a)
original=json.loads(raw[20:20+n])
size,kind=struct.unpack_from("<II",raw,20+n)
assert kind==0x004e4942 and size==len(raw)-28-n
original_buf=raw[28+n:]
def values(i,fmt,width):
    a=original["accessors"][i];v=original["bufferViews"][a["bufferView"]]
    flat=struct.unpack_from("<"+fmt*(width*a["count"]),original_buf,v.get("byteOffset",0)+a.get("byteOffset",0))
    return [flat[i:i+width] for i in range(0,len(flat),width)]
primitives=original["meshes"][0]["primitives"];attrs=primitives[0]["attributes"]
points=values(attrs["POSITION"],"f",3);normals=values(attrs["NORMAL"],"f",3)
joints=values(attrs["JOINTS_0"],"H",4);weights=values(attrs["WEIGHTS_0"],"f",4)
faces=[[x[0] for x in values(p["indices"],"I",1)] for p in primitives]
materials=[set() for p in points]
for zone,ids in enumerate(faces):
    for i in ids:materials[i].add(zone)
seams={i for i,m in enumerate(materials) if len(m)>1}
def unit(v):
    l=math.sqrt(sum(a*a for a in v))
    return tuple(a/l for a in v) if l>1e-10 else (0.,1.,0.)
def sqdist(a,b):return sum((x-y)**2 for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def flatten(a):return [x for row in a for x in row]
orig_triangles=sum(len(f) for f in faces)//3
reports=[]
for label,grid,max_ratio in [("LOD1",.022,.80),("LOD2",.041,.60)]:
    clusters=defaultdict(list)
    for i,p in enumerate(points):
        # Keep each material interface and the extrema of the mesh unchanged.
        dominant=joints[i][max(range(4),key=lambda j:weights[i][j])]
        if i in seams or p[1]<.002 or p[1]>1.778:key=("pin",i)
        else:key=("cell",tuple(sorted(materials[i])),dominant,*(math.floor(x/grid) for x in p))
        clusters[key].append(i)
    remap={};newp=[];newn=[];newj=[];neww=[]
    max_delta=0
    for group in clusters.values():
        k=len(newp)
        centre=tuple(sum(points[i][a] for i in group)/len(group) for a in range(3))
        normal=unit(tuple(sum(normals[i][a] for i in group) for a in range(3)))
        weight=defaultdict(float)
        for i in group:
            remap[i]=k
            max_delta=max(max_delta,math.sqrt(sqdist(points[i],centre)))
            for j,w in zip(joints[i],weights[i]):weight[j]+=w
        chosen=sorted(weight.items(),key=lambda x:(-x[1],x[0]))[:4]
        chosen=[(j,w) for j,w in chosen if w>0]
        total=sum(w for j,w in chosen)
        assert total>0
        newp.append(centre);newn.append(normal)
        newj.append([j for j,w in chosen]+[0]*(4-len(chosen)))
        neww.append([w/total for j,w in chosen]+[0.]*(4-len(chosen)))
    zones=[];discarded=0
    for f in faces:
        ids=[];seen=set()
        for k in range(0,len(f),3):
            tri=tuple(remap[i] for i in f[k:k+3])
            if len(set(tri))<3:discarded+=1;continue
            key=tuple(sorted(tri))
            if key in seen:discarded+=1;continue
            a,b,c=(newp[i] for i in tri)
            area=cross(tuple(y-x for x,y in zip(a,b)),tuple(y-x for x,y in zip(a,c)))
            if sum(x*x for x in area)<1e-16:discarded+=1;continue
            seen.add(key);ids.extend(tri)
        assert ids
        zones.append(ids)
    # Remove unreferenced vertices after degeneracy removal.
    used=sorted(set(i for f in zones for i in f));compact={old:i for i,old in enumerate(used)}
    for i in range(len(zones)):zones[i]=[compact[j] for j in zones[i]]
    newp=[newp[i] for i in used];newn=[newn[i] for i in used];newj=[newj[i] for i in used];neww=[neww[i] for i in used]
    triangles=sum(map(len,zones))//3
    assert triangles<=orig_triangles*max_ratio,(label,triangles,orig_triangles,max_ratio)
    assert max_delta<=math.sqrt(3)*grid and len(newp)<len(points)
    g=copy.deepcopy(original);buf=bytearray(original_buf)
    def add(values,fmt,ctype,typ,count,**extra):
        while len(buf)%4:buf.append(0)
        offset=len(buf);buf.extend(struct.pack("<"+fmt*len(values),*values))
        g["bufferViews"].append({"buffer":0,"byteOffset":offset,"byteLength":len(buf)-offset})
        g["accessors"].append(dict(bufferView=len(g["bufferViews"])-1,componentType=ctype,type=typ,count=count,**extra))
        return len(g["accessors"])-1
    newattrs={"POSITION":add(flatten(newp),"f",5126,"VEC3",len(newp),min=[min(p[k] for p in newp) for k in range(3)],max=[max(p[k] for p in newp) for k in range(3)]),"NORMAL":add(flatten(newn),"f",5126,"VEC3",len(newp)),"JOINTS_0":add(flatten(newj),"H",5123,"VEC4",len(newp)),"WEIGHTS_0":add(flatten(neww),"f",5126,"VEC4",len(newp))}
    for prim,ids in zip(g["meshes"][0]["primitives"],zones):
        prim["attributes"]=newattrs;prim["indices"]=add(ids,"I",5125,"SCALAR",len(ids))
    while len(buf)%4:buf.append(0)
    g["buffers"][0]["byteLength"]=len(buf)
    encoded=json.dumps(g,separators=(",",":")).encode();encoded+=b" "*((-len(encoded))%4)
    dest=out/("Athlete_"+label+".glb")
    dest.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(encoded)+len(buf))+struct.pack("<II",len(encoded),0x4e4f534a)+encoded+struct.pack("<II",len(buf),0x004e4942)+buf)
    report={"lod":label,"grid_m":grid,"vertices":len(newp),"triangles":triangles,"ratio":triangles/orig_triangles,"max_rest_vertex_displacement_m":max_delta,"material_seams_pinned":len(seams),"degenerate_or_duplicate_triangles_removed":discarded,"limitations":"experimental clustering; not validated for deformation, silhouette or visual seams"}
    reports.append(report);print("LOD_U05B",json.dumps(report))
assert reports[1]["triangles"]<reports[0]["triangles"]
(out/"lod-report.json").write_text(json.dumps(reports,indent=2))
print("LOD_U05B_PASS")
