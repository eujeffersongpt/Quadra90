from pathlib import Path
import re
s=Path("godot/pitch_view.gd").read_text()
parts=["extends RefCounted"]
for name in ("ELEVATION","BROADCAST_FOV","MIN_DISTANCE","MAX_YAW"):
    match=re.search(r"^const "+name+r"\s*=.*$",s,re.M)
    assert match,name
    parts.append(match.group())
for name in ("target_yaw","eye_vector","rotated_distance","screen_direction"):
    match=re.search(r"^static func "+name+r"\(.*?(?=^\S|\Z)",s,re.M|re.S)
    assert match,name
    parts.append(match.group().rstrip())
Path("godot/tests/camera_math_oracle.gd").write_text("\n\n".join(parts)+"\n")
print("CAMERA_ORACLE_EXTRACTED")
