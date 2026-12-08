#!/usr/bin/env bash
set -euo pipefail
APK=build/Quadra90_0.3.0_debug.apk
PKG=com.quadra90.prototype.test030
SDK="$ANDROID_HOME"
IMAGE='system-images;android-35;google_apis;x86_64'
mkdir -p build/logs build/visual
python3 - "$APK" <<'PY'
import sys,zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    names=z.namelist()
    for abi in ('arm64-v8a','x86_64'):
        assert any(n.startswith('lib/'+abi+'/') and n.endswith('.so') for n in names),abi
PY
test -c /dev/kvm
sudo chmod a+rw /dev/kvm
sdkmanager --sdk_root="$SDK" emulator "$IMAGE"
printf 'no\n' | avdmanager create avd --force -n q90_api35 -k "$IMAGE"
"$SDK/emulator/emulator" -avd q90_api35 -no-window -no-snapshot -no-boot-anim -no-audio -gpu swiftshader_indirect > build/logs/emulator.txt 2>&1 &
EMU_PID=$!
cleanup() {
  adb logcat -d -v threadtime > build/logs/android-logcat.txt 2>&1 || true
  adb exec-out screencap -p > build/visual/android-last.png 2>/dev/null || true
  adb emu kill >/dev/null 2>&1 || true
  kill "$EMU_PID" >/dev/null 2>&1 || true
}
trap cleanup EXIT
timeout 240 adb wait-for-device
for i in $(seq 1 180); do
  [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break
  sleep 2
done
test "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1
adb shell wm size 720x1280
adb shell wm density 160
adb shell input keyevent 82
adb install "$APK"
adb logcat -c
ACTIVITY=$(adb shell cmd package resolve-activity --brief "$PKG" | tr -d '\r' | tail -1)
[[ "$ACTIVITY" = "$PKG/"* ]]
adb shell am start -W -n "$ACTIVITY"
wait_marker() {
  for i in $(seq 1 90); do
    adb logcat -d -s godot:V Godot:V > build/logs/android-godot.txt
    if grep -q "$1" build/logs/android-godot.txt; then return 0; fi
    sleep 2
  done
  return 1
}
wait_marker Q90_ANDROID_READY
adb exec-out screencap -p > build/visual/android-menu.png
read -r X Y < <(grep -m1 'QA_TAP ' build/logs/motion_030d.log | sed 's/.*QA_TAP //')
python3 - "$X" "$Y" <<'PY' > build/logs/tap.txt
import sys,struct
with open('build/visual/android-menu.png','rb') as f: h=f.read(24)
w,ht=struct.unpack('>II',h[16:24])
assert w>ht and abs(w/ht-16/9)<.1,(w,ht)
print(round(int(sys.argv[1])*w/1280),round(int(sys.argv[2])*ht/720))
PY
read -r X Y < build/logs/tap.txt
adb shell input tap "$X" "$Y"
wait_marker 'Q90_ANDROID_SCENE 3'
wait_marker Q90_ANDROID_PLAY_120
adb shell pidof "$PKG"
adb exec-out screencap -p > build/visual/android-match.png
if grep -E 'SCRIPT ERROR:|SHADER ERROR:|FATAL EXCEPTION' build/logs/android-godot.txt; then exit 1; fi
adb logcat -d -b crash > build/logs/android-crash.txt
if grep -F "$PKG" build/logs/android-crash.txt; then exit 1; fi
echo 'ANDROID_SMOKE_PASS: installed, menu, scene 3, 120 physics ticks'
