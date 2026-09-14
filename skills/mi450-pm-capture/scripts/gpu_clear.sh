#!/usr/bin/env bash
# Clear every process holding the GPU, and keep clearing while new ones respawn.
#
# Two traps this avoids, both of which bit earlier attempts:
#   - `pgrep -f <pattern>` matches THIS script's own command line, so a naive
#     kill loop kills itself on the first iteration. Matching is done on the
#     executable name and on KFD ownership instead, and $$ / children are excluded.
#   - The offending workload is a sequential driver: killing one run just starts the
#     next. It has to be re-checked for several rounds before the GPU is really free.
#
# sshd sessions are never touched -- killing those disconnects the owner rather than
# stopping the job.
#
#   sudo -v && ./gpu_clear.sh [rounds]
set -uo pipefail

SMI="${SMI:-/opt/rocm/bin/rocm-smi}"
ROUNDS="${1:-8}"
SELF=$$

kfd_pids() {
    timeout 20 "$SMI" --showpids 2>/dev/null \
        | awk 'NR>2 && NF>=4 && $1 ~ /^[0-9]+$/ {print $1}'
}
kfd_desc() {
    timeout 20 "$SMI" --showpids 2>/dev/null \
        | awk 'NR>2 && NF>=4 && $1 ~ /^[0-9]+$/ {printf "%s:%s ", $1, $2}'
}

for r in $(seq 1 "$ROUNDS"); do
    pids=$(kfd_pids)
    # Exclude this script, its children, and anything that is an sshd session.
    victims=""
    for p in $pids; do
        [ "$p" = "$SELF" ] && continue
        comm=$(ps -o comm= -p "$p" 2>/dev/null)
        case "$comm" in sshd*|"") continue;; esac
        victims="$victims $p"
    done

    if [ -z "${victims// /}" ]; then
        echo "round $r: GPU clear"
        exit 0
    fi

    echo "round $r: killing$(for p in $victims; do
        printf ' %s(%s,%s)' "$p" "$(ps -o comm= -p "$p" 2>/dev/null)" \
                            "$(ps -o user= -p "$p" 2>/dev/null)"; done)"
    for p in $victims; do sudo kill -9 "$p" 2>/dev/null; done
    sleep 4
done

echo "still held after $ROUNDS rounds: $(kfd_desc)" >&2
exit 1
