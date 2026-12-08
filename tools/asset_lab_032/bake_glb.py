"""Write the offline retargeted local rotations to the anatomical GLB.
Each athlete can now play one skeleton, with no donor rig at runtime.
"""
import json,struct,math,sys
from pathlib import Path
src,tracks,out=map(Path,sys.argv[1:4])
clips=json.loads(tracks.read_text())
if len(sys.argv)==5:
    kicks=json.loads(Path(sys.argv[4]).read_text())
    assert set(kicks)=={"kick_01","kick_02","kick_03","kick_05"}
    clips.update(kicks)
data=src.read_bytes()
magic,ver,total,n,typ=struct.unpack_from("<4sIIII",data)
assert (magic,ver,total,typ)==(b"glTF",2,len(data),0x4e4f534a)
g=json.loads(data[20:20+n]);offset=20+n
size,kind=struct.unpack_from("<II",data,offset)
assert kind==0x004e4942
buf=bytearray(data[offset+8:offset+8+size])
names={x["name"]:i for i,x in enumerate(g["nodes"])}
def accessor(vals,kind,count,**extra):
    while len(buf)%4:buf.append(0)
    off=len(buf)
    buf.extend(struct.pack("<"+"f"*len(vals),*vals))
    g["bufferViews"].append({"buffer":0,"byteOffset":off,"byteLength":len(buf)-off})
    g["accessors"].append(dict(bufferView=len(g["bufferViews"])-1,componentType=5126,count=count,type=kind,**extra))
    return len(g["accessors"])-1
g["animations"]=[]
for label,clip in clips.items():
    times=clip["times"]; count=len(times)
    assert count>=10 and all(b>a for a,b in zip(times,times[1:]))
    t=accessor(times,"SCALAR",count,min=[times[0]],max=[times[-1]])
    channels=[];samplers=[]
    rotations=clip["rotations"]
    if label.startswith("kick_"):
        assert len(rotations)==8
        # Explicitly restore untracked locomotion bones to their neutral rotation.
        for bone in clips["idle"]["rotations"]:
            rotations.setdefault(bone,[[0,0,0,1] for _ in times])
    for bone,keys in rotations.items():
        assert len(keys)==count and all(len(q)==4 and abs(sum(x*x for x in q)-1)<1e-3 for q in keys)
        # Quaternion hemisphere continuity avoids long interpolations.
        for i in range(1,count):
            if sum(a*b for a,b in zip(keys[i-1],keys[i]))<0: keys[i]=[-x for x in keys[i]]
        v=accessor([x for q in keys for x in q],"VEC4",count)
        channels.append({"sampler":len(samplers),"target":{"node":names[bone],"path":"rotation"}})
        samplers.append({"input":t,"output":v,"interpolation":"LINEAR"})
    assert len(channels)>=20
    g["animations"].append({"name":label,"channels":channels,"samplers":samplers})
assert len(g["animations"])==(9 if len(sys.argv)==5 else 5)
g["buffers"][0]["byteLength"]=len(buf)
raw=json.dumps(g,separators=(",",":")).encode();raw+=b" "*((-len(raw))%4)
out.write_bytes(struct.pack("<4sII",b"glTF",2,28+len(raw)+len(buf))+struct.pack("<II",len(raw),0x4e4f534a)+raw+struct.pack("<II",len(buf),0x004e4942)+buf)
print("ANATOMY_BAKED_PASS",len(g["animations"]),len(g["skins"][0]["joints"]),out.stat().st_size)
