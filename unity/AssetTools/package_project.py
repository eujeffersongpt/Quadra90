"""Build a project handoff, not an APK. Include only tracked source and audited derived assets."""
import hashlib,json,os,subprocess,sys,zipfile
from pathlib import Path
assets,log,dest=map(Path,sys.argv[1:4])
dest.parent.mkdir(parents=True,exist_ok=True)
sha=lambda data:hashlib.sha256(data).hexdigest()
# Require each critical regression family, including the new period and input checks.
evidence=log.read_text()
required=("UNITY_CORE_PARITY_PASS","FOOT_U05D_PASS","TACTICS_U03E_PASS",
          "KEEPER_LAW_U03F_PASS","PERIOD_U03G_PASS","TOUCH_U06A_PASS cases=66",
          "MOTION_U05C_PASS","MATCH_U03_PASS ticks=21600","CAMERA_U04A_PASS",
          "SELECTION_U06C_PASS","GOAL_FRAME_U03H_PASS","KEEPER_RELEASE_U03I_PASS",
          "FIRST_TOUCH_U06D_PASS","AUDIO_U07B_PASS","STADIUM_U07A_PASS",
          "PRESENTATION_U04B_PASS","MATCH_TICK_GC_PASS ticks=600")
for marker in required:
    assert marker in evidence, f"Missing validation: {marker}"
subprocess.run(["git","diff","--exit-code","HEAD","--","unity"],check=True)
revision=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
tracked=subprocess.check_output(["git","ls-files","-z","unity","docs"],text=True).split("\0")
entries={}
def add(path,data):
    assert path not in entries and ".." not in Path(path).parts
    entries[path]=data
for f in sorted(tracked):
    if not f:continue
    p=Path(f)
    if f.startswith("unity/"):
        relative=f.removeprefix("unity/")
        assert relative.split("/")[0] not in {"Library","Temp","Logs","Builds","UserSettings"}
        add(relative,p.read_bytes())
    elif f.startswith("docs/unity-") or f in {"docs/adr/001-engine-selection.md","docs/football-mocap-033a.md"}:
        add(f,p.read_bytes())
reports={}
for name,report in [("Athlete.glb","athlete-report.json"),("Athlete_LOD1.glb","LOD1-report.json"),("Athlete_LOD2.glb","LOD2-report.json")]:
    raw=(assets/name).read_bytes()
    audit=json.loads((assets/report).read_text())
    assert sha(raw)==audit["sha256"] and audit["bones"]==163 and len(audit["clips"])==9
    add("Assets/Quadra90/Imported/"+name,raw)
    reports[name]=audit
for f in ["athlete-report.json","LOD1-report.json","LOD2-report.json","source-body.json","CMU-LICENSE.md","CMU-revision.txt","PROVENANCE.md","lod-report.json"]:
    add("Evidence/"+f,(assets/f).read_bytes())
add("Evidence/parity.log",log.read_bytes())
add("Evidence/manifest.json",json.dumps({"revision":revision,"workflow_run":os.environ.get("GITHUB_RUN_ID","local"),"editor_executed":False,"apk_generated":False,"portable_tests":"passed","assets":{k:v["sha256"] for k,v in reports.items()}},indent=2).encode())
assert "ProjectSettings/ProjectVersion.txt" in entries and "Packages/manifest.json" in entries
assert "Assets/Quadra90/Editor/AndroidDiagnostic.cs" in entries
assert "README-PRIMEIRA-IMPORTACAO.md" in entries
add("Evidence/SHA256.json",json.dumps({k:sha(v) for k,v in sorted(entries.items())},indent=2).encode())
with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for name,data in sorted(entries.items()):
        info=zipfile.ZipInfo("Quadra90-Unity/"+name,(2026,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(info,data)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None and len(z.namelist())==len(entries)
    for name,data in entries.items():assert sha(z.read("Quadra90-Unity/"+name))==sha(data)
print("UNITY_HANDOFF_PASS",revision,"files",len(entries),"bytes",dest.stat().st_size,"sha256",sha(dest.read_bytes()))
