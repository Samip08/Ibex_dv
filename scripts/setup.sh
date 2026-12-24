#!/usr/bin/env bash
# One-command setup for a fresh clone (Ubuntu 24.04 / WSL2).
#   ./scripts/setup.sh                   run every stage
#   ./scripts/setup.sh venv spike        run chosen stages: apt deps venv links spike ibex verilator uvm check
# Every stage is safe to re-run: it skips work that is already done.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS="$REPO/tools"
VENV="$REPO/venv"
DEPS="$REPO/deps"                 # third-party code lives here; git-ignored, never committed
IBEX="$DEPS/ibex"
SPIKE_SRC="$DEPS/riscv-isa-sim"
# shellcheck disable=SC1091
source "$REPO/scripts/versions.env"
IBEX_CONFIG="maxperf"
IBEX_SIM="$IBEX/build/lowrisc_ibex_ibex_simple_system_0/sim-verilator/Vibex_simple_system"
VLT_SRC="$DEPS/verilator"
VLT_PREFIX="$TOOLS/verilator-uvm"   # kept off PATH so the simple_system flow keeps the apt Verilator
UVM_DIR="$DEPS/uvm"
export PATH="$TOOLS/bin:$PATH"

log() { printf '\n==== %s ====\n' "$*"; }

stage_apt() {
  log "system packages (asks for sudo)"
  sudo apt-get update
  sudo apt-get install -y git make gcc g++ perl flex bison autoconf \
      python3 python3-venv python3-pip verilator gtkwave srecord \
      device-tree-compiler libboost-regex-dev libboost-system-dev \
      gcc-riscv64-unknown-elf \
      wget z3 help2man libfl2 libfl-dev zlib1g-dev
}

clone_pinned() {   # url commit dir
  local url="$1" commit="$2" dir="$3"
  [ -n "$commit" ] || { echo "ERROR: empty commit for $url in scripts/versions.env"; exit 1; }
  [ -d "$dir/.git" ] || git clone "$url" "$dir"
  git -C "$dir" checkout --quiet "$commit"
  git -C "$dir" submodule update --init --recursive
  echo "$dir is at $(git -C "$dir" rev-parse --short HEAD)"
}

stage_deps() {
  log "third-party code (cloned into deps/, pinned in scripts/versions.env)"
  mkdir -p "$DEPS"
  clone_pinned "$IBEX_URL" "$IBEX_COMMIT" "$IBEX"
  clone_pinned "$SPIKE_URL" "$SPIKE_COMMIT" "$SPIKE_SRC"
}

stage_venv() {
  log "python virtualenv"
  [ -d "$VENV" ] || python3 -m venv "$VENV"
  local req="$REPO/requirements.txt"
  [ -f "$REPO/requirements.lock" ] && req="$REPO/requirements.lock"
  "$VENV/bin/pip" install --upgrade pip
  "$VENV/bin/pip" install -r "$req"
}

stage_links() {
  log "riscv32-unknown-elf-* names (Ibex's Makefile uses them)"
  mkdir -p "$TOOLS/bin"
  for t in gcc objcopy objdump nm ar ld as size; do
    if ! command -v "riscv32-unknown-elf-$t" >/dev/null 2>&1 \
       && command -v "riscv64-unknown-elf-$t" >/dev/null 2>&1; then
      ln -sf "$(command -v "riscv64-unknown-elf-$t")" "$TOOLS/bin/riscv32-unknown-elf-$t"
      echo "linked riscv32-unknown-elf-$t"
    fi
  done
}

stage_spike() {
  log "Spike"
  if [ -x "$TOOLS/bin/spike" ]; then echo "already built, skipping"; return; fi
  mkdir -p "$REPO/build/spike-build"
  ( cd "$REPO/build/spike-build"
    "$SPIKE_SRC/configure" --prefix="$TOOLS"
    make -j"$(nproc)"
    make install )
}

stage_ibex() {
  log "Ibex simple_system simulator (config: $IBEX_CONFIG)"
  if [ -x "$IBEX_SIM" ]; then echo "already built, skipping"; return; fi
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
  ( cd "$IBEX"
    fusesoc --cores-root=. run --target=sim --setup --build \
        lowrisc:ibex:ibex_simple_system $(python3 util/ibex_config.py "$IBEX_CONFIG" fusesoc_opts) )
}

stage_verilator() {
  log "Verilator $VERILATOR_TAG for UVM"
  if [ -x "$VLT_PREFIX/bin/verilator" ]; then echo "already built, skipping"; return; fi
  mkdir -p "$DEPS"
  clone_pinned "$VERILATOR_URL" "$VERILATOR_TAG" "$VLT_SRC"
  ( cd "$VLT_SRC"
    unset VERILATOR_ROOT
    autoconf
    ./configure --prefix="$VLT_PREFIX"
    make -j"$(nproc)"
    make install )
}

stage_uvm() {
  log "UVM library"
  if [ -n "$(find "$UVM_DIR" -name uvm_pkg.sv -print -quit 2>/dev/null)" ]; then echo "already present, skipping"; return; fi
  mkdir -p "$UVM_DIR"
  wget -O "$DEPS/uvm.tar.gz" "$UVM_URL"
  tar -xzf "$DEPS/uvm.tar.gz" -C "$UVM_DIR"
  rm "$DEPS/uvm.tar.gz"
}

stage_check() {
  log "environment check"
  # shellcheck disable=SC1091
  source "$REPO/scripts/env.sh"
  if [ -f "$REPO/scripts/check_env.sh" ]; then bash "$REPO/scripts/check_env.sh"; fi
  if [ -x "$IBEX_SIM" ]; then echo "OK       Ibex simulator built"; else echo "MISSING  Ibex simulator"; fi
}

run_stage() {
  case "$1" in
    all) for s in apt deps venv links spike ibex verilator uvm check; do run_stage "$s"; done ;;
    apt) stage_apt ;;  deps) stage_deps ;;  venv) stage_venv ;;  links) stage_links ;;
    spike) stage_spike ;;  ibex) stage_ibex ;;  check) stage_check ;;
    verilator) stage_verilator ;;  uvm) stage_uvm ;;
    *) echo "unknown stage: $1"; exit 1 ;;
  esac
}

stages=("$@"); [ ${#stages[@]} -gt 0 ] || stages=(all)
for st in "${stages[@]}"; do run_stage "$st"; done
echo; echo "setup finished: ${stages[*]}"
