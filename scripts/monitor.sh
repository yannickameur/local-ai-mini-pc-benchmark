#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
while true; do
  date '+%Y-%m-%d %H:%M:%S'
  free -m
  ollama ps
  cat /proc/pressure/memory
  grep -E '^pswpin |^pswpout ' /proc/vmstat
  echo '----------------------------------------'
  sleep 1
done
