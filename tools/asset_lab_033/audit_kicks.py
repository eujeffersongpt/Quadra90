"""Inspect four actual soccer kick recordings; estimate candidate swing windows, not ball contact.
Source CMU via EntVista's cleaned BVH redistribution. No commercial assets from games.
"""
import hashlib,json,math,re,sys
from pathlib import Path
import numpy as np
def parse(path):
    raw=path.read_text()
    header,motion=re.split(r"\bMOTION\b",raw,maxsplit=1)
    tokens=re.findall(r"[{}]|[^\s{}]+",header)
    i=0; cursor=0; nodes=[]
    def take(expected=None):
        nonlocal i
        x=tokens[i];i+=1
        if expected is not None:assert x==expected,(x,expected)
        return x
    def node(parent,kind):
        nonlocal cursor
        name=take() if kind!="End" else nodes[parent]["name"]+"_end"
        if kind=="End":take("Site")
        index=len(nodes); d={"name":name,"parent":parent,"offset":None,"channels":[],"start":0};nodes.append(d)
        take("{")
        while True:
            key=take()
            if key=="}":break
            if key=="OFFSET":d["offset"]=np.array([float(take()) for _ in range(3)])
            elif key=="CHANNELS":
                n=int(take());d["start"]=cursor;d["channels"]=[take() for _ in range(n)];cursor+=n
            elif key in ("JOINT","End"):node(index,key)
            else:raise ValueError(key)
        assert d["offset"] is not None
    take("HIERARCHY");take("ROOT");node(-1,"ROOT")
    assert i==len(tokens)
    m=re.search(r"Frames:\s*(\d+)\s+Frame Time:\s*([\d.eE+-]+)\s*",motion)
    assert m
    count=int(m.group(1));dt=float(m.group(2))
    frames=np.fromstring(motion[m.end():],sep=" ").reshape(count,cursor)
    assert count>100 and .007<dt<.010 and np.isfinite(frames).all()
    return nodes,frames,dt
def rot(axis,deg):
    a=np.deg2rad(deg);c=np.cos(a);s=np.sin(a);r=np.zeros((len(a),3,3))
    r[:,0,0]=r[:,1,1]=r[:,2,2]=1
    k="XYZ".index(axis);u=(k+1)%3;v=(k+2)%3
    r[:,u,u]=r[:,v,v]=c;r[:,u,v]=-s;r[:,v,u]=s
    return r
def fk(nodes,frames):
    n=len(frames);points=[];orient=[]
    for d in nodes:
        p=np.broadcast_to(d["offset"],(n,3)).copy()
        r=np.broadcast_to(np.eye(3),(n,3,3)).copy()
        for k,c in enumerate(d["channels"]):
            x=frames[:,d["start"]+k]
            if c.endswith("position"):p[:,"XYZ".index(c[0])]+=x
            elif c.endswith("rotation"):r=r@rot(c[0],x)
            else:raise ValueError(c)
        parent=d["parent"]
        if parent>=0:
            p=points[parent]+np.einsum("nij,nj->ni",orient[parent],p)
            r=orient[parent]@r
        points.append(p);orient.append(r)
    return np.stack(points,axis=1)
def choose(nodes,side):
    def key(n):return re.sub(r"[^a-z]","",n.lower())
    options=[side+"foot",side+"ankle",("left" if side=="l" else "right")+"foot",("left" if side=="l" else "right")+"ankle"]
    for opt in options:
        for i,n in enumerate(nodes):
            if key(n["name"])==opt:return i
    raise ValueError(("missing foot",side,[n["name"] for n in nodes]))
def measure(path):
    nodes,frames,dt=parse(path)
    pts=fk(nodes,frames)
    rest=fk(nodes,np.zeros((1,frames.shape[1])))[0]
    span=float(np.ptp(rest[:,1]));assert span>0
    rel=pts-pts[:,0:1,:]
    out={}
    for side in ("l","r"):
        i=choose(nodes,side)
        speed=np.linalg.norm(np.diff(rel[:,i,:],axis=0),axis=1)/(dt*span)
        # 50ms moving mean to avoid choosing a one-sample jitter artifact.
        window=max(1,round(.05/dt));smooth=np.convolve(speed,np.ones(window)/window,mode="same")
        peak=int(np.argmax(smooth))
        out[side]={"joint":nodes[i]["name"],"peak_frame":peak+1,"peak_s":round((peak+1)*dt,4),"peak_body_heights_per_s":round(float(smooth[peak]),4)}
    return {"file":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"frames":len(frames),"fps":round(1/dt,3),"duration_s":round((len(frames)-1)*dt,3),"joints":len(nodes),"joint_names":[n["name"] for n in nodes],"candidate_swing_peaks":out,"limitation":"Not verified contact; no ball track in BVH; inspect motion and calibrate before action integration."}
if __name__=="__main__":
    root=Path(sys.argv[1]);files=sorted(root.glob("*.bvh"));assert len(files)==4
    reports=[measure(p) for p in files]
    assert all(r["candidate_swing_peaks"]["l"]["peak_body_heights_per_s"]>0 and r["candidate_swing_peaks"]["r"]["peak_body_heights_per_s"]>0 for r in reports)
    (root/"inventory.json").write_text(json.dumps(reports,indent=2))
    for r in reports: print("FOOTBALL_CLIP",r["file"],r["frames"],r["candidate_swing_peaks"])
    print("FOOTBALL_SOURCE_AUDIT_PASS",len(reports))
