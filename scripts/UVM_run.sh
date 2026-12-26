#!/usr/bin/env bash
# Run from anywhere:  ./scripts/UVM_run.sh
set -eo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
source scripts/env.sh

mkdir -p build
I=deps/ibex
P=$I/vendor/lowrisc_ip/ip/prim/rtl
G=$I/vendor/lowrisc_ip/ip/prim_generic/rtl

"$UVM_VERILATOR" --binary --timing --vpi -j 0 -Wno-fatal -Wno-lint -Wno-style \
  --timescale 1ns/1ps --top-module tb_top --Mdir build/uvm \
  +define+RVFI +define+UVM_NO_DPI \
  +incdir+"$UVM_HOME/src" +incdir+UVM +incdir+$I/rtl +incdir+$P \
  +incdir+$I/vendor/lowrisc_ip/dv/sv/dv_utils \
  "$UVM_HOME/src/uvm_pkg.sv" \
  $P/prim_util_pkg.sv $P/prim_mubi_pkg.sv $P/prim_secded_pkg.sv $G/prim_ram_1p_pkg.sv \
  $P/prim_cipher_pkg.sv $P/prim_count_pkg.sv \
  $I/rtl/ibex_pkg.sv $I/rtl/ibex_cheriot_pkg.sv $I/rtl/ibex_tracer_pkg.sv \
  UVM/ibex_mem_intf.sv UVM/core_ibex_rvfi_if.sv UVM/my_test_pkg.sv UVM/ibex_tb_top.sv \
  -y $I/rtl -y $P -y $G -y $I/syn/rtl +libext+.sv

./build/uvm/Vtb_top