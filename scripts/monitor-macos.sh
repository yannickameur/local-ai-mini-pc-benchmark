#!/bin/bash
set -eu
while true; do
    date -u '+%Y-%m-%dT%H:%M:%SZ'
    sysctl hw.memsize vm.swapusage
    vm_stat
    memory_pressure -Q
    sysctl kern.memorystatus_vm_pressure_level 2>/dev/null || true
    ioreg -r -d 1 -c IOAccelerator |
        awk 'match($0, /"Device Utilization %"=[0-9]+/) { print substr($0, RSTART, RLENGTH) }
             match($0, /"In use system memory"=[0-9]+/) { print substr($0, RSTART, RLENGTH) }'
    OLLAMA_HOST=127.0.0.1:${BENCH_MONITOR_PORT:-11434} ollama ps
    pmset -g therm
    pmset -g batt | sed -n '1p'
    ps -axo rss=,pcpu=,comm= | awk '/\/ollama( |$)|\/ollama runner/ { print "ollama_process:", $1, $2 }'
    sleep 1
done
