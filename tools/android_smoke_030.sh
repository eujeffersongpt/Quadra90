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
echo "Disk before SDK installation"
df -h "$HOME" "$SDK"
timeout -k 10s 180s sdkmanager --sdk_root="$SDK" emulator "$IMAGE"
echo "Disk after SDK installation"
df -h "$HOME" "$SDK"
printf 'no\n' | timeout -k 5s 60s avdmanager create avd --force -n q90_api35 -k "$IMAGE"
# This disposable smoke-test AVD needs no large persistent data partition.
AVD_CONFIG="$HOME/.android/avd/q90_api35.avd/config.ini"
test -f "$AVD_CONFIG"
sed -i '/^disk.dataPartition.size=/d' "$AVD_CONFIG"
printf '\ndisk.dataPartition.size=2048M\n' >> "$AVD_CONFIG"
df -h "$HOME" "$SDK" | tee build/logs/android-disk.txt
test "$(df -Pk "$HOME" | awk 'NR==2 {print $4}')" -ge 8388608
export ANDROID_SERIAL=emulator-5554
ADB="$SDK/platform-tools/adb"
EMU="$SDK/emulator/emulator"
# Never allow a stalled transport to consume the entire job.
adb() { timeout -k 5s 25s "$ADB" -s "$ANDROID_SERIAL" "$@"; }
timeout -k 5s 20s "$ADB" start-server
"$EMU" -accel-check
"$EMU" -avd q90_api35 -port 5554 -no-window -no-snapshot -no-boot-anim -no-audio -no-metrics -gpu swiftshader_indirect -memory 3072 -cores 2 > build/logs/emulator.txt 2>&1 &
EMU_PID=$!
cleanup() {
  rc=$?
  trap - EXIT
  set +e
  timeout -k 2s 8s "$ADB" devices -l >> build/logs/android-boot.txt 2>&1
  timeout -k 2s 12s "$ADB" -s "$ANDROID_SERIAL" logcat -d -v threadtime > build/logs/android-logcat.txt 2>&1
  if timeout -k 2s 8s "$ADB" -s "$ANDROID_SERIAL" exec-out screencap -p > build/visual/android-last.tmp 2>/dev/null && test -s build/visual/android-last.tmp; then
    mv build/visual/android-last.tmp build/visual/android-last.png
  else
    rm -f build/visual/android-last.tmp
  fi
  timeout -k 2s 8s "$ADB" -s "$ANDROID_SERIAL" emu kill >/dev/null 2>&1
  kill "$EMU_PID" >/dev/null 2>&1
  if [ "$rc" -ne 0 ]; then tail -n 80 build/logs/emulator.txt >&2; fi
  exit "$rc"
}
trap cleanup EXIT
echo "Starting Android boot probe ($ANDROID_SERIAL)"
deadline=$((SECONDS + 300))
booted=0
while [ "$SECONDS" -lt "$deadline" ]; do
  if ! kill -0 "$EMU_PID" 2>/dev/null; then echo 'Emulator process exited before boot' >&2; exit 1; fi
  state=$(timeout -k 2s 5s "$ADB" -s "$ANDROID_SERIAL" get-state 2>/dev/null || true)
  boot=""
  if [ "$state" = device ]; then
    boot=$(timeout -k 2s 8s "$ADB" -s "$ANDROID_SERIAL" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)
  fi
  printf 'boot elapsed=%ss state=%s completed=%s\n' "$((300 + SECONDS - deadline))" "$state" "$boot" | tee -a build/logs/android-boot.txt
  if [ "$boot" = 1 ] && timeout -k 2s 8s "$ADB" -s "$ANDROID_SERIAL" shell cmd package list packages android >/dev/null 2>&1; then booted=1; break; fi
  sleep 3
done
if [ "$booted" -ne 1 ]; then echo 'Android boot deadline exceeded' >&2; exit 1; fi
echo 'ANDROID_BOOT_PASS'
adb shell wm size 720x1280
adb shell wm density 160
adb shell input keyevent 82
timeout -k 5s 120s "$ADB" -s "$ANDROID_SERIAL" install "$APK"
adb logcat -c
ACTIVITY=$(adb shell cmd package resolve-activity --brief "$PKG" | tr -d '\r' | tail -1)
[[ "$ACTIVITY" = "$PKG/"* ]]
adb shell am start -W -n "$ACTIVITY"
wait_marker() {
  for i in $(seq 1 90); do
    if ! adb logcat -d -s godot:V Godot:V > build/logs/android-godot.txt; then return 1; fi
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
