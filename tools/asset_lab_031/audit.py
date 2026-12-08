"""Audit an immutable CC0 animation package before using it in the game."""
import hashlib,json,struct,sys,zipfile
from pathlib import Path
archive=Path(sys.argv[1])
out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
assert digest=="64ca5ab4a92c9da079c5e88ca509391b0a58a24ccf2a1307b16e2f0fc6b23ffc",digest
report=[]
with zipfile.ZipFile(archive) as z:
    for i,entry in enumerate(z.infolist()):
        if not entry.filename.lower().endswith(".glb"): continue
        data=z.read(entry)
        magic,version,size,n,typ=struct.unpack_from("<4sIIII",data)
        assert magic==b"glTF" and version==2 and size==len(data) and typ==0x4e4f534a
        g=json.loads(data[20:20+n])
        # GLB must be self-contained before flattening its name.
        assert not any("uri" in b and not b["uri"].startswith("data:") for b in g.get("buffers",[])+g.get("images",[]))
        dst=out/f"{i:03d}_{Path(entry.filename).name}"
        dst.write_bytes(data)
        report.append({"file":dst.name,"source":entry.filename,"sha256":hashlib.sha256(data).hexdigest(),"joints":[len(s.get("joints",[])) for s in g.get("skins",[])],"clips":[{"name":a.get("name",""),"channels":len(a.get("channels",[]))} for a in g.get("animations",[])],"meshes":len(g.get("meshes",[]))})
assert report and sum(len(x["clips"]) for x in report)>=30
assert any(x["joints"] and max(x["joints"])>=30 for x in report)
(out.parent/"inventory.json").write_text(json.dumps({"archive_sha256":digest,"license":"CC0-1.0","files":report},indent=2))
print("ASSET_INVENTORY_PASS",len(report),sum(len(x["clips"]) for x in report))
