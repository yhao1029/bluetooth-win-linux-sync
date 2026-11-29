#!/bin/sh
# Basic entry point: installed CLI, or the adjacent unpacked portable/source tree.
set -eu
if command -v bluetooth-bridge >/dev/null 2>&1; then exec bluetooth-bridge wizard "$@"; fi
bridge_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ -f "$bridge_root/bridge.py" ]; then exec /usr/bin/python3 -I "$bridge_root/bridge.py" wizard "$@"; fi
printf '%s\n' 'Download and extract the portable archive first; run bluetooth-sync.sh from that folder, or install a native package.' >&2
exit 1
