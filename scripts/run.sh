#!/usr/bin/env bash
# usage: scripts/run.sh path/to/program.elf [extra simulator args, e.g. -t for a waveform]
#        BUG=1 scripts/run.sh ...   runs the buggy simulator built by scripts/build_bug.sh
#        OUT_DIR=some/folder scripts/run.sh ...   write the outputs there instead of <repo>/out/
# Runs the Ibex simple_system simulator. Output (trace, logs, waveform) goes to <repo>/out/
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SIM="$REPO/deps/ibex/build/lowrisc_ibex_ibex_simple_system_0/sim-verilator/Vibex_simple_system"
if [ -n "${BUG:-}" ]; then   # BUG=1 scripts/run.sh ... -> use the buggy simulator
  SIM="$(find "$REPO/deps/ibex/build-bug" -name Vibex_simple_system -type f 2>/dev/null | head -n1)"
  [ -n "$SIM" ] || { echo "buggy simulator not built: run ./scripts/build_bug.sh"; exit 1; }
  echo "[BUG=1] using buggy simulator"
fi
[ -x "$SIM" ] || { echo "simulator not built: run ./scripts/setup.sh ibex"; exit 1; }
[ -n "${1:-}" ] || { echo "usage: $0 program.elf [simulator args]"; exit 1; }
ELF="$(realpath "$1")"; shift
OUT="${OUT_DIR:-$REPO/out}"
mkdir -p "$OUT" && cd "$OUT" || exit 1
rm -f trace_core_*.log
"$SIM" --meminit=ram,"$ELF" "$@"