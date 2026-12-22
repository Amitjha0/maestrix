#!/bin/sh
# Runs one heavy command (tests, type-check, build, install) at a time on this
# machine, across all agents and sessions, unless memory is critical.
# Usage: sh heavy.sh <command> [args...]     Exit 75 = memory critical, not run.
# The lock belongs to the process, so it is freed even if the command crashes.
[ $# -gt 0 ] || { echo "usage: sh heavy.sh <command> [args...]" >&2; exit 64; }

# Already inside a heavy job: run directly, or it would wait for itself.
[ -n "$MAESTRIX_HEAVY" ] && [ "$1" != --locked ] && exec "$@"

if [ "$1" != --locked ]; then
  lock="${MAESTRIX_LOCK:-$HOME/.claude/maestrix-heavy.lock}"
  mkdir -p "$(dirname "$lock")"
  export MAESTRIX_HEAVY=1
  echo "[heavy] $(date +%T) waiting for a turn: $*" >&2
  if command -v lockf >/dev/null; then exec lockf -k "$lock" sh "$0" --locked "$@"
  elif command -v flock >/dev/null; then exec flock "$lock" sh "$0" --locked "$@"
  fi
  echo "[heavy] no lock tool here; running without a queue" >&2
  exec "$@"
fi
shift

# 1 = fine, 2 = tight, 4 = critical
pressure() {
  if [ -n "$MAESTRIX_PRESSURE" ]; then echo "$MAESTRIX_PRESSURE"  # for testing
  elif [ -r /proc/meminfo ]; then
    awk '/^MemTotal/{t=$2} /^MemAvailable/{a=$2} END{p=a*100/t; print (p<5)?4:(p<15)?2:1}' /proc/meminfo
  else sysctl -n kern.memorystatus_vm_pressure_level 2>/dev/null || echo 1
  fi
}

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
echo "[heavy] $(date +%T) started, memory level $(pressure): $*" >&2
exec nice -n 10 "$@"
