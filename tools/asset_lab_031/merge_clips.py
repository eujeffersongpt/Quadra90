"""Build a reusable CC0 GLB with locomotion clips on its original mannequin rig.
No third-party game assets. Fail closed on incompatible joint maps.
"""
import copy,json,struct,sys
from pathlib import Path
d=Path(sys.argv[1])
output=Path(sys.argv[2])
def read(path):
    data=path.read_bytes()
    magic,ver,n,jlen,jtype=struct.unpack_from("<4sIIII",data)
    assert (magic,ver,n,jtype)==(b"glTF",2,len(data),0x4e4f534a)
    doc=json.loads(data[20:20+jlen])
    off=20+jlen
    size,typ=struct.unpack_from("<II",data,off)
    assert typ==0x004e4942 and len(doc["buffers"])==1
    return doc,bytearray(data[off+8:off+8+size])
def one(name):
    paths=list(d.glob("*_"+name+".glb"))
    assert len(paths)==1,(name,paths)
    return paths[0]
dst,buf=read(one("KinemIQ_Mannequin"))
dst["animations"]=[]
names={}
for i,node in enumerate(dst["nodes"]):
    if node.get("name"):
        assert node["name"] not in names,node["name"]
        names[node["name"]]=i
joint_set={j for skin in dst["skins"] for j in skin["joints"]}
summary=[]
for label,source in (("idle","Idle_relaxed"),("walk","Walk_forwards"),("jog","Run_jog_forwards"),("sprint","Run_sprint"),("recover","Move_get_up_from_the_ground")):
    src,chunk=read(one(source))
    off=len(buf)
    assert off%4==0
    bv=len(dst["bufferViews"])
    acc=len(dst["accessors"])
    for view in src["bufferViews"]:
        v=copy.deepcopy(view)
        assert v.get("buffer",0)==0
        v["byteOffset"]=v.get("byteOffset",0)+off
        dst["bufferViews"].append(v)
    for item in src["accessors"]:
        a=copy.deepcopy(item)
        if "bufferView" in a: a["bufferView"]+=bv
        if "sparse" in a:
            for key in ("indices","values"): a["sparse"][key]["bufferView"]+=bv
        dst["accessors"].append(a)
    buf.extend(chunk)
    while len(buf)%4: buf.append(0)
    a=copy.deepcopy(src["animations"][0])
    a["name"]=label
    channels=[]
    unmapped=[]
    for c in a["channels"]:
        target=c["target"]
        source_name=src["nodes"][target["node"]].get("name","")
        i=names.get(source_name)
        if i is None:
            unmapped.append(source_name)
            continue
        if i not in joint_set or target["path"] not in ("rotation","translation","scale"): continue
        target["node"]=i
        channels.append(c)
    assert len(channels)>=20,(source,len(channels),unmapped)
    a["channels"]=channels
    for sample in a["samplers"]:
        sample["input"]+=acc
        sample["output"]+=acc
    dst["animations"].append(a)
    summary.append({"clip":label,"mapped_joint_channels":len(channels),"unmapped":unmapped})
dst["buffers"][0]["byteLength"]=len(buf)
raw=json.dumps(dst,separators=(",",":")).encode()
raw+=b" "*((-len(raw))%4)
total=12+8+len(raw)+8+len(buf)
output.write_bytes(struct.pack("<4sII",b"glTF",2,total)+struct.pack("<II",len(raw),0x4e4f534a)+raw+struct.pack("<II",len(buf),0x004e4942)+buf)
output.with_suffix(".json").write_text(json.dumps(summary,indent=2))
print("LOCOMOTION_BUNDLE_PASS",summary)
