# source this in every new terminal:  source scripts/env.sh
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export REPO
[ -f "$REPO/venv/bin/activate" ] && source "$REPO/venv/bin/activate"
export PATH="$REPO/tools/bin:$PATH"
export SPIKE_PATH="$REPO/tools/bin"
export SPIKE_PATH="$REPO/tools/bin"
export UVM_VERILATOR="$REPO/tools/verilator-uvm/bin/verilator"
_uvm_pkg="$(find "$REPO/deps/uvm" -name uvm_pkg.sv -print -quit 2>/dev/null || true)"
[ -n "$_uvm_pkg" ] && export UVM_HOME="${_uvm_pkg%/src/uvm_pkg.sv}"
unset _uvm_pkg
