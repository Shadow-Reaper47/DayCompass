#!/usr/bin/env bash
# Run only inside a disposable GitHub-hosted Linux runner.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${DC_EMULATOR_RUNNER:-} == github-hosted ]]
cd "$(dirname "$0")/../.."
sdk="$ANDROID_HOME"
image="system-images;android-36;google_apis;x86_64"
export ANDROID_AVD_HOME="$RUNNER_TEMP/avd"
mkdir -p "$ANDROID_AVD_HOME"
sdkmanager --install "emulator" "$image" > /dev/null
avd_path="$ANDROID_AVD_HOME/daycompass-ci.avd"
echo no | avdmanager create avd --force -n daycompass-ci --package "$image" --device pixel_6 --path "$avd_path"
test -s "$avd_path/config.ini"
if [[ ! -s "$ANDROID_AVD_HOME/daycompass-ci.ini" ]]; then
  printf 'avd.ini.encoding=UTF-8\npath=%s\ntarget=android-36\n' "$avd_path" > "$ANDROID_AVD_HOME/daycompass-ci.ini"
fi
"$sdk/emulator/emulator" -list-avds
test -e /dev/kvm
sudo chgrp "$(id -gn)" /dev/kvm
sudo chmod g+rw /dev/kvm
export ANDROID_SERIAL=emulator-5554
adb start-server
"$sdk/emulator/emulator" @daycompass-ci -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot \
    -gpu swiftshader_indirect -camera-back none -camera-front none > "$RUNNER_TEMP/emulator.log" 2>&1 &
emulator=$!
trap 'kill "$emulator" 2>/dev/null || true' EXIT
for n in {1..120}; do
  if ! kill -0 "$emulator"; then tail -80 "$RUNNER_TEMP/emulator.log"; exit 1; fi
  if [[ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" == 1 ]]; then break; fi
  sleep 2
done
[[ "$(adb shell getprop sys.boot_completed | tr -d '\r')" == 1 ]]
adb shell input keyevent 82
adb shell svc wifi disable
adb shell svc data disable
# Exercise the actual download before the separate instrumented Gradle build.
package=org.daycompass.planner
"$sdk/build-tools/35.0.0/apksigner" verify downloads/DayCompass.apk
adb install downloads/DayCompass.apk
adb shell dumpsys package "$package" > "$RUNNER_TEMP/version"
grep -F "versionName=$(sed 's/^v//' downloads/VERSION)" "$RUNNER_TEMP/version"
adb shell am start -W -n "$package/.MainActivity" | grep -F 'Status: ok'
sleep 5
adb shell pidof "$package"
adb shell dumpsys activity activities > "$RUNNER_TEMP/activities"
grep -E "(mResumedActivity|topResumedActivity).*org.daycompass.planner" "$RUNNER_TEMP/activities"
adb uninstall "$package"
apk=$(find play/build/outputs/apk/debug -name '*.apk' -print -quit)
testapk=$(find play/build/outputs/apk/androidTest/debug -name '*.apk' -print -quit)
adb install "$apk"
adb install "$testapk"
for stage in create verify; do
  if [[ $stage = verify ]]; then
    sleep 3
    adb shell am force-stop org.daycompass.planner
    adb install -r "$apk"
  fi
  adb shell am instrument -w -e stage "$stage" \
    org.daycompass.planner.test/org.daycompass.planner.PlannerSmoke | tee "$RUNNER_TEMP/result"
  grep -F "result=PASS-$stage" "$RUNNER_TEMP/result" || {
    adb logcat -d -s AndroidRuntime:E chromium:E | tail -20
    cat "$RUNNER_TEMP/result"
    exit 1
  }
done
