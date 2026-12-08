import json,struct,sys,math,hashlib
from pathlib import Path
p=Path(sys.argv[1]); raw=p.read_bytes()
magic,ver,size,n,tag=struct.unpack_from("<4sIIII",raw)
assert (magic,ver,size,tag)==(b"glTF",2,len(raw),0x4e4f534a)
g=json.loads(raw[20:20+n])
length,tag=struct.unpack_from("<II",raw,20+n)
assert tag==0x004e4942 and 28+n+length==len(raw)
buf=raw[28+n:]
types={"SCALAR":1,"VEC3":3,"VEC4":4,"MAT4":16}
formats={5123:"H",5125:"I",5126:"f"}
def read(i):
    a=g["accessors"][i];v=g["bufferViews"][a["bufferView"]];fmt=formats[a["componentType"]]
    count=a["count"]*types[a["type"]];start=v.get("byteOffset",0)+a.get("byteOffset",0)
    assert start+count*struct.calcsize(fmt)<=v.get("byteOffset",0)+v["byteLength"]
    data=struct.unpack_from("<"+fmt*count,buf,start)
    assert all(math.isfinite(x) for x in data)
    return data
skin=g["skins"][0];joints=skin["joints"];assert len(joints)==163 and len(set(joints))==163
assert len(read(skin["inverseBindMatrices"]))==16*len(joints)
primitives=g["meshes"][0]["primitives"]
assert len(primitives)==5
attrs=primitives[0]["attributes"];positions=read(attrs["POSITION"]);weights=read(attrs["WEIGHTS_0"]);boneids=read(attrs["JOINTS_0"])
vertices=len(positions)//3
assert len(weights)==len(boneids)==4*vertices
assert all(0<=j<len(joints) for j in boneids)
assert all(abs(sum(weights[i:i+4])-1)<1e-5 and min(weights[i:i+4])>=0 for i in range(0,len(weights),4))
triangles=0
for prim in primitives:
    assert prim["attributes"]==attrs
    indices=read(prim["indices"])
    assert len(indices)%3==0 and max(indices)<vertices
    triangles+=len(indices)//3
assert 1.77<max(positions[1::3])-min(positions[1::3])<1.79
clips={}
for anim in g["animations"]:
    label=anim["name"];assert label not in clips
    keys=0;duration=0;targets=set()
    for ch in anim["channels"]:
        assert ch["target"]["path"]=="rotation" and ch["target"]["node"] in joints
        assert ch["target"]["node"] not in targets
        targets.add(ch["target"]["node"])
        sm=anim["samplers"][ch["sampler"]]
        ts=read(sm["input"]);qs=read(sm["output"])
        assert len(ts)>=10 and len(qs)==4*len(ts) and all(b>a for a,b in zip(ts,ts[1:]))
        assert all(abs(sum(x*x for x in qs[i:i+4])-1)<.001 for i in range(0,len(qs),4))
        assert all(sum(qs[i+j]*qs[i+4+j] for j in range(4))>=-1e-5 for i in range(0,len(qs)-4,4))
        keys+=len(ts);duration=max(duration,ts[-1])
    clips[label]={"channels":len(targets),"keys":keys,"duration":duration}
assert set(clips)=={"idle","walk","jog","sprint","recover","kick_01","kick_02","kick_03","kick_05"},clips
report={"sha256":hashlib.sha256(raw).hexdigest(),"vertices":vertices,"triangles":triangles,"bones":len(joints),"materials":5,"clips":clips,"limitations":["material zones only","no LOD","not a Unity import or visual approval"]}
Path(sys.argv[2]).write_text(json.dumps(report,indent=2))
print("UNITY_ASSET_U05A_PASS",json.dumps(report))
