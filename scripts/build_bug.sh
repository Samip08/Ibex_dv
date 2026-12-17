#!/usr/bin/env bash
# usage: scripts/build_bug.sh
# Builds a second Ibex simulator with BUG_TEST defined into deps/ibex/build-bug/.
# The clean simulator in deps/ibex/build/ is not touched.
# Run it after inject_bug.py; use it with: BUG=1 scripts/run.sh program.elf
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IBEX="$REPO/deps/ibex"
BUILD="$IBEX/build-bug"
IBEX_CONFIG="maxperf"                      # same config setup.sh uses for the clean build
export PATH="$REPO/tools/bin:$PATH"

# shellcheck disable=SC1091
source "$REPO/venv/bin/activate"
cd "$IBEX"
rm -rf "$BUILD"                            # always a fresh build, so old bugs never linger

fusesoc --cores-root=. run --target=sim --setup --build --build-root="$BUILD" \
    lowrisc:ibex:ibex_simple_system $(python3 util/ibex_config.py "$IBEX_CONFIG" fusesoc_opts) \
    --verilator_options=-DBUG_TEST

SIM="$(find "$BUILD" -name Vibex_simple_system -type f | head -n1)"
[ -n "$SIM" ] || { echo "ERROR: buggy simulator not found in $BUILD"; exit 1; }
echo "buggy sim built: $SIM"