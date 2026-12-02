#!/usr/bin/env bash
# Secretless Gradle QA only. Retry only the recorded Maven Central classpath 429.
set -euo pipefail

if (( $# < 2 )) || [[ "$1" != '--' ]]; then
  echo 'Usage: qa_gradle_with_maven_retry.sh -- gradle-command [arguments...]' >&2
  exit 2
fi
shift
delay="${TELEBOTS_QA_MAVEN_RETRY_DELAY_SECONDS:-45}"
[[ "$delay" =~ ^(0|[1-9][0-9]?)$ ]] && (( delay <= 60 )) || exit 2
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT

for attempt in 1 2 3; do
  set +e
  "$@" 2>&1 | tee "$work/attempt.log"
  statuses=("${PIPESTATUS[@]}")
  set -e
  command_status="${statuses[0]}"
  (( statuses[1] == 0 )) || exit 1
  if (( command_status == 0 )); then exit 0; fi
  if (( attempt == 3 )) ||
    ! grep -Fq "Could not resolve all artifacts for configuration 'classpath'" "$work/attempt.log" ||
    ! grep -Eq 'Could not (GET|HEAD).*https://repo\.maven\.apache\.org/maven2/.*Received status code 429 from server' "$work/attempt.log"; then
    exit "$command_status"
  fi
  printf 'Maven Central HTTP 429 resolving the build classpath; retry %s/2 after %ss.\n' "$attempt" "$((delay * attempt))" >&2
  sleep "$((delay * attempt))"
done
