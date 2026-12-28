#!/bin/sh
# Runs one heavy command (tests, type-check, build, install) at a time on this
# machine, across all agents and sessions, unless memory is critical.
# A quick job (jest, vitest, eslint or prettier on 1 to 10 named files) has a queue
# of its own, so it does not wait behind a full suite while memory is fine.
# Usage: sh heavy.sh <command> [args...]     Exit 75 = memory critical, not run.
#        sh heavy.sh --machine               What this machine can take right now.
# The lock belongs to the process, so it is freed even if the command crashes.
[ $# -gt 0 ] || { echo "usage: sh heavy.sh <command> [args...] | --machine" >&2; exit 64; }

# 1 = fine, 2 = tight, 4 = critical
pressure() {
  if [ -n "$MAESTRIX_PRESSURE" ]; then echo "$MAESTRIX_PRESSURE"  # for testing
  elif [ -r /proc/meminfo ]; then
    awk '/^MemTotal/{t=$2} /^MemAvailable/{a=$2} END{p=a*100/t; print (p<5)?4:(p<15)?2:1}' /proc/meminfo
  else sysctl -n kern.memorystatus_vm_pressure_level 2>/dev/null || echo 1
  fi
}

# Free memory in GB
free_gb() {
  if [ -n "$MAESTRIX_FREE" ]; then echo "$MAESTRIX_FREE"  # for testing
  elif [ -r /proc/meminfo ]; then awk '/^MemAvailable/{print int($2/1048576)}' /proc/meminfo
  else
    pct=$(memory_pressure -Q 2>/dev/null | awk '/free percentage/{print int($NF)}')
    echo $(( $(sysctl -n hw.memsize 2>/dev/null || echo 0) / 1073741824 * ${pct:-0} / 100 ))
  fi
}

# Agents that think use little memory; the tests and servers they start use a lot,
# and those have their own limits. So the agent count drops only when memory is short.
if [ "$1" = --machine ]; then
  p=$(pressure); f=$(free_gb)
  if [ "$p" = 4 ]; then agents=3 servers=0 browsers=0
  elif [ "$p" = 2 ] || [ "$f" -lt 4 ]; then agents=8 servers=1 browsers=1
  elif [ "$f" -lt 8 ]; then agents=12 servers=2 browsers=2
  else agents=15 servers=2 browsers=3
  fi
  echo "cores=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo unknown) free_gb=$f memory_level=$p"
  echo "agents=$agents servers=$servers browsers=$browsers"
  exit 0
fi

# True for a run on 1 to 10 named files. Settings files do not count as targets.
quick() {
  while :; do case "${1##*/}" in npx|pnpm|yarn|exec) shift ;; *) break ;; esac; done
  case "${1##*/}" in jest|vitest|eslint|prettier) shift ;; *) return 1 ;; esac
  files=0
  for a in "$@"; do
    case "$a" in -*|*config*|*.json) continue ;; esac
    if [ -d "$a" ]; then return 1; elif [ -f "$a" ]; then files=$((files + 1)); fi
  done
  [ "$files" -gt 0 ] && [ "$files" -le 10 ]
}

# Already inside a heavy job: run directly, or it would wait for itself.
[ -n "$MAESTRIX_HEAVY" ] && [ "$1" != --locked ] && exec "$@"

if [ "$1" != --locked ]; then
  lock="${MAESTRIX_LOCK:-$HOME/.claude/maestrix-heavy.lock}"
  export MAESTRIX_LANE=full
  if quick "$@" && [ "$(pressure)" = 1 ] && [ "$(free_gb)" -ge 6 ]; then
    MAESTRIX_LANE=quick; lock="$lock-quick"
  fi
  mkdir -p "$(dirname "$lock")"
  export MAESTRIX_HEAVY=1
  echo "[heavy] $(date +%T) waiting for a turn ($MAESTRIX_LANE queue): $*" >&2
  if command -v lockf >/dev/null; then exec lockf -k "$lock" sh "$0" --locked "$@"
  elif command -v flock >/dev/null; then exec flock "$lock" sh "$0" --locked "$@"
  fi
  echo "[heavy] no lock tool here; running without a queue" >&2
  exec "$@"
fi
shift

# Tight is normal on a busy machine, and running alone is protection enough, so
# do not wait for it. Critical: wait up to 1 minute, then give up.
tries=${MAESTRIX_TRIES:-30}
while [ "$(pressure)" = 4 ] && [ "$tries" -gt 0 ]; do
  tries=$((tries - 1)); sleep 2
done
if [ "$(pressure)" = 4 ]; then
  echo "[heavy] memory is critical; not run: $*" >&2
  exit 75
fi
# One test run starts a process per core by default, which can fill the memory on
# its own. Allow one per 2 GB of free memory, from 2 up to half the cores.
cores=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)
n=$(($(free_gb) / 2))
[ "$n" -gt $((cores / 2)) ] && n=$((cores / 2))
{ [ "$n" -lt 2 ] || [ "$MAESTRIX_LANE" = quick ]; } && n=2
n=${MAESTRIX_WORKERS:-$n}
export VITEST_MAX_WORKERS="$n" VITEST_MAX_FORKS="$n" VITEST_MAX_THREADS="$n"
# ponytail: covers "npx jest" and "jest"; for "npm test" with jest the caller adds
# "-- --maxWorkers=N", since jest has no setting for it in the environment.
runner=${1##*/}; [ "$runner" = npx ] && runner=${2:-}
case "$runner:$*" in
  jest:*--maxWorkers*|jest:*--runInBand*|jest:*" -w"*|jest:*" -i"*) ;;
  jest:*) set -- "$@" "--maxWorkers=$n" ;;
esac

echo "[heavy] $(date +%T) started, memory level $(pressure), up to $n test processes: $*" >&2
exec nice -n 10 "$@"
