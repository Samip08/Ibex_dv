#!/usr/bin/env bash
miss=0
ok(){ printf "OK       %-26s %s\n" "$1" "$2"; }
bad(){ printf "MISSING  %-26s %s\n" "$1" "$2"; miss=$((miss+1)); }
chk(){ command -v "$1" >/dev/null 2>&1 && ok "$1" "$("$1" --version 2>&1 | head -n1)" || bad "$1" "$2"; }
echo "== environment =="
[ -n "$VIRTUAL_ENV" ] && ok "venv" "$VIRTUAL_ENV" || bad "venv" "not active (source scripts/env.sh)"
ok "python3" "$(which python3)"
echo "== build tools =="
for t in git make gcc g++ perl flex bison autoconf dtc; do chk $t "sudo apt install $t"; done
echo "== hardware tools =="
for t in verilator fusesoc gtkwave spike; do chk $t "not installed"; done
echo "== RISC-V toolchain =="
CC=""
for c in riscv32-unknown-elf-gcc riscv64-unknown-elf-gcc riscv-none-elf-gcc; do
  command -v $c >/dev/null 2>&1 && CC=$c && break
done
[ -n "$CC" ] && ok "compiler" "$CC" || bad "riscv gcc" "none of the 3 names found"
chk riscv32-unknown-elf-gcc "run ./scripts/setup.sh links"
chk riscv64-unknown-elf-objdump "needed for disassembly"
chk riscv64-unknown-elf-objcopy "needed for hex/bin output"
echo "== python packages =="
for m in cocotb pyuvm fusesoc edalize numpy scipy pandas matplotlib yaml; do
  python3 -c "import $m; print('OK       %-26s' % '$m', getattr($m,'__version__',''))" 2>/dev/null || bad "$m" "pip install $m"
done
echo "== UVM (SystemVerilog) =="
chk z3 "run ./scripts/setup.sh apt"
v="${UVM_VERILATOR:-}"
[ -x "$v" ] && ok "uvm verilator" "$("$v" --version 2>&1 | head -n1)" || bad "uvm verilator" "run ./scripts/setup.sh verilator"
[ -f "${UVM_HOME:-}/src/uvm_pkg.sv" ] && ok "uvm library" "$UVM_HOME" || bad "uvm library" "run ./scripts/setup.sh uvm"
echo "== functional tests =="
tmp=$(mktemp -d)
printf '.globl _start\n_start: li a0,1\n        j _start\n' > $tmp/t.S
if [ -n "$CC" ] && $CC -march=rv32im -mabi=ilp32 -nostdlib -nostartfiles -Wl,-Ttext=0x80000000 -o $tmp/t.elf $tmp/t.S 2>/dev/null; then
  ok "rv32im compile" "works"
  if command -v spike >/dev/null 2>&1; then
    timeout 2 spike --isa=rv32im --log-commits $tmp/t.elf >/dev/null 2>$tmp/log
    grep -q "0x" $tmp/log && ok "spike --log-commits" "produces a commit log" || bad "spike run" "no commit log produced"
  fi
else bad "rv32im compile" "compiler cannot build rv32 code"; fi
rm -rf $tmp
echo; echo "missing/failed: $miss"
