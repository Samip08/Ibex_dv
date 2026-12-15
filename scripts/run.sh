#!/usr/bin/env bash
# usage: scripts/run.sh path/to/program.elf [extra simulator args, e.g. -t for a waveform]
# Runs the Ibex simple_system simulator. Output (trace, logs, waveform) goes to <repo>/out/
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SIM="$REPO/deps/ibex/build/lowrisc_ibex_ibex_simple_system_0/sim-verilator/Vibex_simple_system"
[ -x "$SIM" ] || { echo "simulator not built: run ./scripts/setup.sh ibex"; exit 1; }
[ -n "${1:-}" ] || { echo "usage: $0 program.elf [simulator args]"; exit 1; }
ELF="$(realpath "$1")"; shift
mkdir -p "$REPO/out" && cd "$REPO/out" || exit 1
rm -f trace_core_*.log
"$SIM" --meminit=ram,"$ELF" "$@"
