#!/bin/sh
# Extract the archive somewhere writable, then run this launcher.
set -eu
cd -- "$(dirname -- "$0")"
if [ ! -x .venv/bin/python ]; then
    python3 install.py
fi
exec .venv/bin/python pac-man.py "${1:-config.json}"
