"""Integrate the anatomical renderer into the production scene on the research branch.
Existing avatar remains as a hidden support rig. No changes to gameplay or camera.
"""
from pathlib import Path
import shutil,sys
R=Path(__file__).resolve().parents[2]; P=R/"godot"
asset=Path(sys.argv[1])
assert asset.is_file()
dst=P/"athlete_032";dst.mkdir(exist_ok=True)
shutil.copyfile(asset,dst/"athlete_motion.glb")
shutil.copyfile(Path(__file__).with_name("athlete_runtime.gd"),P/"athlete_runtime_032.gd")
s=(P/"pitch_view.gd").read_text()
def swap(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
swap('const Avatar020=preload("res://avatar_020.gd")','const Avatar020=preload("res://avatar_020.gd")\nconst Athlete032=preload("res://athlete_runtime_032.gd")')
swap('\tavatar.setup(id,shirt,deep,skin)','''\tavatar.setup(id,shirt,deep,skin)
\tvar athlete032=Athlete032.new()
\tavatar.add_child(athlete032)
\tif athlete032.setup(id,shirt,deep,skin):
\t\tavatar.visual.hide()
\telse:
\t\tpush_error("Anatomical athlete failed to initialize: %d" % id)''')
swap('parts.append({"avatar":avatar,"node":p,','parts.append({"athlete032":athlete032,"avatar":avatar,"node":p,')
swap('\t\tpiece.avatar.action_pose(p,model.time,piece.node.to_local(p.pose_contact))','\t\tpiece.avatar.action_pose(p,model.time,piece.node.to_local(p.pose_contact))\n\t\tpiece.athlete032.sync_motion(speed,delta,p,model.time,model.ball.owner==p.id)\n\t\tpiece.athlete032.sync_support(piece.avatar.skeleton,p,model.time)\n\t\tpiece.athlete032.sync_contact(p,model.time)')
(P/"pitch_view.gd").write_text(s)
print("RUNTIME_032_INTEGRATED")
