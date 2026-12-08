"""Verify actual Android diagnostic artifact; never generates or installs an APK."""
import argparse,hashlib,subprocess,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("apk",type=Path);p.add_argument("--apksigner",required=True,type=Path);p.add_argument("--aapt",required=True,type=Path);a=p.parse_args()
assert a.apk.is_file(),"APK absent"
with zipfile.ZipFile(a.apk) as z:
    names=z.namelist()
    for abi in ("arm64-v8a","x86_64"):
        assert any(n.startswith("lib/"+abi+"/") and n.endswith("/libil2cpp.so") for n in names),abi
    assert "AndroidManifest.xml" in names and z.testzip() is None
subprocess.run([str(a.apksigner),"verify","--verbose","--print-certs",str(a.apk)],check=True)
badging=subprocess.check_output([str(a.aapt),"dump","badging",str(a.apk)],text=True)
assert "name='com.quadra90.unity.diagnostic'" in badging and "versionName='0.9.0'" in badging
print("UNITY_ANDROID_ARTIFACT_PASS",hashlib.sha256(a.apk.read_bytes()).hexdigest(),a.apk.stat().st_size)
