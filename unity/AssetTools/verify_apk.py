"""Verify the Unity diagnostic APK. This does not build or launch Android."""
import argparse
import hashlib
import re
import subprocess
import zipfile
from pathlib import Path

APP_ID = "com.quadra90.unity.diagnostic"
VERSION_NAME = "0.9.0"
VERSION_CODE = "90"
REQUIRED_FILES = {
    "AndroidManifest.xml",
    "lib/arm64-v8a/libil2cpp.so",
    "lib/x86_64/libil2cpp.so",
}


def verify_archive(apk):
    if not apk.is_file():
        raise ValueError("APK absent")
    with zipfile.ZipFile(apk) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("APK contains duplicate ZIP entries")
        for name in sorted(REQUIRED_FILES):
            if name not in names or not archive.getinfo(name).file_size:
                raise ValueError(f"APK missing nonempty {name}")
        corrupt = archive.testzip()
        if corrupt is not None:
            raise ValueError(f"APK ZIP checksum failed: {corrupt}")
    with apk.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksum(apk, digest, checksum):
    match = re.fullmatch(r"([0-9A-Fa-f]{64})  ([^\r\n]+)", checksum.read_text().strip("\r\n"))
    if not match or match[2] != apk.name or match[1].lower() != digest:
        raise ValueError("APK does not match its exported SHA-256 file")


def verify_badging(badging):
    package = next((line for line in badging.splitlines() if line.startswith("package:")), "")
    fields = dict(re.findall(r"(\w+)='([^']*)'", package))
    expected = {"name": APP_ID, "versionName": VERSION_NAME, "versionCode": VERSION_CODE}
    if any(fields.get(key) != value for key, value in expected.items()):
        raise ValueError(f"Wrong diagnostic package or version: {package or 'package metadata absent'}")
    if not any(line.startswith("launchable-activity:") for line in badging.splitlines()):
        raise ValueError("APK has no launcher activity")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--apksigner", required=True, type=Path)
    parser.add_argument("--aapt", required=True, type=Path)
    parser.add_argument("--checksum", type=Path, help="Unity export's .apk.sha256 file; auto-used if beside the APK")
    args = parser.parse_args()
    try:
        digest = verify_archive(args.apk)
        sidecar = args.apk.with_suffix(args.apk.suffix + ".sha256")
        if args.checksum is not None or sidecar.exists():
            verify_checksum(args.apk, digest, args.checksum or sidecar)
        subprocess.run([str(args.apksigner), "verify", "--verbose", "--print-certs", str(args.apk)], check=True)
        badging = subprocess.check_output([str(args.aapt), "dump", "badging", str(args.apk)], encoding="utf-8", errors="replace")
        verify_badging(badging)
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        parser.exit(1, f"UNITY_ANDROID_ARTIFACT_FAIL: {error}\n")
    print("UNITY_ANDROID_ARTIFACT_PASS", digest, args.apk.stat().st_size)


if __name__ == "__main__":
    main()
