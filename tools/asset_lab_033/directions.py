"""Build in-place directional motion candidates from real BVH recordings.
No ball track: timing is a swing proxy. No twist or root translation transfer.
"""
from audit_kicks import parse,fk
from pathlib import Path
import json,sys,re
import numpy as np
root=Path(sys.argv[1]); report=json.loads((root/"inventory.json").read_text())
def key(n):return re.sub("[^a-z]","",n.lower())
def unit(x):
    n=np.linalg.norm(x,axis=-1,keepdims=True)
    assert np.all(n>1e-8)
    return x/n
def find(lookup,*names):
    for n in names:
        if n in lookup:return lookup[n]
    raise ValueError((names,list(lookup)))
out={}
for trial in report:
    nodes,frames,dt=parse(root/trial["file"])
    pts=fk(nodes,frames); lookup={key(n["name"]):i for i,n in enumerate(nodes) if n["channels"]}
    def get(*names):return find(lookup,*names)
    sides={}
    for s,side in [("l","L"),("r","R")]:
        hip=get(s+"femur",s+"upleg",s+"thigh")
        knee=get(s+"tibia",s+"leg",s+"shin")
        ankle=get(s+"foot",s+"ankle")
        arm=get(s+"humerus",s+"upperarm",s+"arm")
        elbow=get(s+"radius",s+"forearm",s+"lowerarm")
        wrist=get(s+"wrist",s+"hand")
        sides[s]=(hip,knee,ankle,arm,elbow,wrist)
    peak=trial["candidate_swing_peaks"]["r"]["peak_frame"]
    start=max(0,peak-round(.40/dt));end=min(len(frames)-1,peak+round(.38/dt))
    assert start<peak<end
    # Fixed heading around the beginning of the approach, preserving torso rotation.
    lateral=pts[start,sides["l"][0]]-pts[start,sides["r"][0]]
    lateral[1]=0.;x=unit(lateral)
    y=np.array([0.,1.,0.]);z=np.cross(x,y)
    axes=np.stack([x,y,z],axis=1)
    indices=list(range(start,end+1,max(1,round(1/(30*dt)))))
    if indices[-1]!=end:indices.append(end)
    times=[(i-start)*dt for i in indices]
    dirs={}
    for s,side in [("l","L"),("r","R")]:
        hip,knee,ankle,arm,elbow,wrist=sides[s]
        for name,a,b in [("upperleg01",hip,knee),("lowerleg01",knee,ankle),("upperarm01",arm,elbow),("lowerarm01",elbow,wrist)]:
            v=unit((pts[indices,b]-pts[indices,a])@axes)
            dirs[name+"."+side]=v.tolist()
    label="kick_"+trial["file"].split("_")[1]
    out[label]={"times":times,"directions":dirs,"swing_peak_s":(peak-start)*dt,"source":trial["file"],"limitation":"direction-only retarget; peak is not observed ball contact"}
    print("KICK_CANDIDATE",label,len(times),round(times[-1],3),round((peak-start)*dt,3))
(root/"directions.json").write_text(json.dumps(out,indent=2))
assert len(out)==4
print("FOOTBALL_DIRECTIONS_PASS")
