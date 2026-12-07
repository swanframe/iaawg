#!/bin/bash
# Usage: bash tools/pilot/run_cycle.sh <cycle> <extra pilot.py args...>
# Runs the pilot for aryaka, redis and splunk in turn; summary lines in runs/<cycle>.out
cd "$(dirname "$0")/../.."
cycle="$1"; shift
mkdir -p output/_pilot/runs
for b in aryaka redis splunk; do
  PYTHONIOENCODING=utf-8 ./venv/Scripts/python.exe tools/pilot/pilot.py "$cycle" "$b" "$@" > "output/_pilot/runs/$cycle-$b.out" 2>&1
  echo "== $b exit=$?"
  grep -E "^\[PILOT\]|^  [a-z0-9-]+ +header_imgs|Traceback|Error" "output/_pilot/runs/$cycle-$b.out" | tail -14
done
