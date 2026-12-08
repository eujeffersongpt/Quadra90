"""0.3.5–0.3.7 experimental stage patches, kept distinct from the stable branch."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parents[2]/"godot"
def change(file,a,b):
    path=P/file
    s=path.read_text()
    assert s.count(a)==1,(file,a,s.count(a))
    path.write_text(s.replace(a,b,1))
stage=sys.argv[1]
if stage=="035":
    # A player moving away from the intercept incurs a bounded reversal cost.
    change("match_model.gd","return maxf(0.0,p.ready-time)+travel+.12",'''var reversal: float=0.0
	if d>.42:
		reversal=clampf(-p.v.dot(offset.normalized())/maxf(accel,.1),0.0,.45)
	return maxf(0.0,p.ready-time)+travel+.12+reversal''')
    # Continuous catching difficulty instead of a discontinuity at one threshold.
    change("play_022.gd","var limit: float=14.0 if lateral<.65 and height<1.35 else 11.5",'''var difficulty: float=maxf(smoothstep(.45,.95,lateral),smoothstep(1.15,1.55,height))
	var limit: float=lerpf(14.0,11.5,difficulty)''')
elif stage=="036":
    # Preserve geometry and camera; improve material contrast and filtered turf detail.
    change("turf_016.gdshader","vec3 grass=mix(vec3(.105,.235,.064),vec3(.137,.282,.080),stripe);","vec3 grass=mix(vec3(.119,.259,.078),vec3(.153,.308,.092),stripe);")
    change("turf_016.gdshader","grain=(noise2(fine)-.5)*.13*fade*detail_level;","if(fade>.005){grain=(noise2(fine)-.5)*.11*fade*detail_level;}")
    change("turf_016.gdshader","SPECULAR=.14;","SPECULAR=.10;")
    change("crowd.gdshader","VERTEX.y += max(0.0, sin(match_time * pace + phase)) * energy * response * 0.20 * animation_quality;","VERTEX.y += max(0.0, sin(match_time * pace + phase)) * energy * response * 0.20 * animation_quality;\n    VERTEX.x += sin(match_time * pace * .38 + phase) * energy * response * .025 * animation_quality;")
elif stage=="037":
    # Bound shadow distance by quality tier. Existing crowd density and scale stay active.
    change("pitch_view.gd","get_viewport().scaling_3d_scale=[.72,.85,1.0][quality_tier]","get_viewport().scaling_3d_scale=[.72,.85,1.0][quality_tier]\n\tfor light in find_children(\"*\",\"DirectionalLight3D\",true,false):\n\t\tlight.directional_shadow_max_distance=[42.0,62.0,88.0][quality_tier]")
else:
    raise ValueError(stage)
print("STAGE_"+stage+"_MATERIALIZED")
