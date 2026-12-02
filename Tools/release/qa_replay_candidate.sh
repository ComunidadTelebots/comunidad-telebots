#!/usr/bin/env bash
set -euo pipefail
apk="$1"
profile="$2"
package='org.comunidadtelebots.dev'
case "$profile" in
  phone) adb shell wm size 1080x2340; adb shell wm density 420 ;;
  tablet-layout) adb shell wm size 1600x2560; adb shell wm density 240 ;;
  *) exit 2 ;;
esac
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
if ! adb install "$apk" >"$work/install" 2>&1; then
  grep -m1 -Eo 'INSTALL_(FAILED|PARSE_FAILED)_[A-Z0-9_]+' "$work/install" || true
  echo '::error::Install failed'
  exit 1
fi
adb shell pm path "$package" | grep -q '^package:'
echo 'INSTALL: PASS'
adb logcat -b crash -b events -c
launch=0
adb shell monkey -p "$package" -c android.intent.category.LAUNCHER 1 >"$work/launch" 2>&1 || launch=$?
sleep 30
adb logcat -b crash -b events -d -v threadtime >"$work/log"
trace=0
python3 "$(dirname "$0")/qa_startup_trace.py" "$work/log" || trace=$?
if (( trace != 0 )); then
  echo '::error::Correlated crash/ANR or diagnostic error during startup'
  exit 1
fi
foreground="$(adb shell dumpsys activity activities | grep -E 'mResumedActivity:|topResumedActivity=' || true)"
if (( launch != 0 )) || ! grep -Fq "$package/" <<<"$foreground" || ! adb shell pidof "$package" >/dev/null; then
  echo '::error::The app did not remain foregrounded; no correlated crash trace found'
  exit 1
fi
echo 'LAUNCH: PASS (foreground after 30 seconds; no account or navigation tested)'
