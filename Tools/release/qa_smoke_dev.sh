#!/usr/bin/env bash
# An offline, fresh-install smoke test. Never use on a physical/user device.
set -euo pipefail
apk="$1"
profile="$2"
package='org.comunidadtelebots.dev'
[[ "$(adb get-serialno)" == emulator-* ]] || exit 2
case "$profile" in
  phone) adb shell wm size 1080x2340; adb shell wm density 420 ;;
  tablet-layout) adb shell wm size 1600x2560; adb shell wm density 240 ;;
  *) exit 2 ;;
esac
work="$(mktemp -d)"
stage="install"
capture=0
finish() {
  local result=$?
  trap - EXIT
  if (( result != 0 )); then
    echo "::error::$profile: $stage failed"
    if (( capture )); then
      adb logcat -b crash -b events -d -v threadtime > "$work/log" || true
      python3 "$(dirname "$0")/qa_startup_trace.py" "$work/log" || true
    fi
  fi
  rm -rf -- "$work"
  exit "$result"
}
trap finish EXIT
echo "PROFILE: $profile"
if ! adb install -r "$apk" > "$work/install" 2>&1; then
  grep -m1 -Eo 'INSTALL_(FAILED|PARSE_FAILED)_[A-Z0-9_]+' "$work/install" || true
  exit 1
fi
adb shell pm clear "$package" | grep -Fxq 'Success'
echo "INSTALL: PASS ($profile; clean app data)"
adb logcat -b crash -b events -c
capture=1

foreground() {
  local activities
  activities="$(adb shell dumpsys activity activities)"
  grep -E 'mResumedActivity:|topResumedActivity=' <<< "$activities" | grep -F "$package/" >/dev/null &&
    adb shell pidof "$package" >/dev/null
}
launch() {
  adb shell monkey -p "$package" -c android.intent.category.LAUNCHER 1 > "$work/launch" 2>&1
}
assert_healthy() {
  adb logcat -b crash -b events -d -v threadtime > "$work/log"
  python3 "$(dirname "$0")/qa_startup_trace.py" "$work/log"
  foreground
}
ui_probe() {
  local mode="$1" attempt result
  for attempt in 1 2 3 4; do
    if timeout 20s adb shell uiautomator dump /data/local/tmp/telebots-qa-window.xml > "$work/ui-status" 2>&1 &&
       adb exec-out cat /data/local/tmp/telebots-qa-window.xml > "$work/window.xml"; then
      if result="$(python3 "$(dirname "$0")/qa_dev_ui_probe.py" "$mode" "$work/window.xml")"; then
        printf '%s\n' "$result"
        return 0
      fi
    fi
    sleep 2
  done
  return 1
}
stage="cold launch"
launch
sleep 30
assert_healthy
echo "COLD START: PASS ($profile; foreground after 30 seconds)"

stage="welcome screen"
if ! start_xy="$(ui_probe welcome)"; then
  echo "WELCOME SCREEN: NOT VERIFIED ($profile; start button not available to UI automation)"
  stage="restart after unverified welcome"
else
  echo "WELCOME SCREEN: PASS ($profile; start button visible)"
  stage="open phone sign-in form"
  read -r start_x start_y <<< "$start_xy"
  [[ "$start_x" =~ ^[0-9]+$ && "$start_y" =~ ^[0-9]+$ ]]
  adb shell input tap "$start_x" "$start_y"
  if ui_probe sign-in > /dev/null; then
    echo "PHONE SIGN-IN FORM: PASS ($profile; no data entered)"
  else
    echo "PHONE SIGN-IN FORM: NOT VERIFIED ($profile; expected view not observed)"
  fi
  assert_healthy
fi

stage="background and resume"
adb shell input keyevent KEYCODE_HOME
for attempt in 1 2 3 4 5; do
  if ! foreground; then break; fi
  sleep 1
done
if foreground; then exit 1; fi
launch
sleep 5
assert_healthy
echo "BACKGROUND AND RESUME: PASS ($profile)"

stage="force stop and relaunch"
adb shell am force-stop "$package"
launch
sleep 10
assert_healthy
echo "FORCE STOP AND RELAUNCH: PASS ($profile)"

if [[ "$profile" == tablet-layout ]]; then
  stage="wide tablet window"
  adb shell wm size 2560x1600
  sleep 8
  assert_healthy
  echo "WIDE TABLET WINDOW: PASS (emulated resize, not physical rotation)"
fi
