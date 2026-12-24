* ok(){ printf "OK       %-26s %s\n" "$1" "$2"; }
bad(){ printf "MISSING  %-26s %s\n" "$1" "$2"; miss=$((miss+1)); }, functions made for formatting the printed outputs, they take two functional arguments/strings

* chk(){ command -v "$1" >/dev/null 2>&1 && ok "$1" "$("$1" --version 2>&1 | head -n1)" || bad "$1" "$2"; }
check as a function gets called to check availability of all tools and functions

* [ -n "$VIRTUAL_ENV" ] && ok "venv" "$VIRTUAL_ENV" || bad "venv" "not active (source scripts/env.sh)"
checks for a shell variable VIRTUAL_ENV -n checks for length 0, it you actually ran source venv/bin/activate the value of VIRTUAL_ENV = /path/to/venv, if not activated the length is 0. ok just prints out OK      venv                    <path>, if the -n test fails meaning VIRTUAL_ENV is not running skips to bad to print MISSING         venv                 not active(source scripts/env.sh)

* for t in git make gcc g++ perl flex bison autoconf dtc; do chk $t "sudo apt install $t"; done
runs a check for all the tools one by one, for loop.  chk "make" "sudo apt install make", it makes 
{command -v "make" ./dev/null 2>&1 && ok "make" "$("make" --version 2>&1 | head -n1)" || bad "make" "sudo apt install make"; }, check for the make file path, if not found result is thrown away by ./dev/null 2>&1 , if found we run print OK      venv                 <path>, if not run bad

* for t in git make gcc g++ perl flex bison autoconf dtc; do chk $t "sudo apt install $t"; done
* for t in verilator fusesoc gtkwave spike; do chk $t "not installed"; done
* for c in riscv32-unknown-elf-gcc riscv64-unknown-elf-gcc riscv-none-elf-gcc; do
* for m in cocotb pyuvm fusesoc edalize numpy scipy pandas matplotlib yaml; do

* for c in riscv32-unknown-elf-gcc riscv64-unknown-elf-gcc riscv-none-elf-gcc; do
  command -v $c >/dev/null 2>&1 && CC=$c && break
done
[ -n "$CC" ] && ok "compiler" "$CC" || bad "riscv gcc" "none of the 3 names found"
checks for the three names, as different distros have different naming conventions, finds the first one and chooses that


* chk riscv32-unknown-elf-gcc "run ./scripts/setup.sh links"
* chk riscv64-unknown-elf-objdump "needed for disassembly"
* chk riscv64-unknown-elf-objcopy "needed for hex/bin output"
three individual checks for components, and the requried comment if they are not found

* for m in cocotb pyuvm fusesoc edalize numpy scipy pandas matplotlib yaml; do
  python3 -c "import $m; print('OK       %-26s' % '$m', getattr($m,'__version__',''))" 2>/dev/null || bad "$m" "pip install $m"
done, this interesting imports the modules first and prints versions, if not found its scrapped and goes to bad "$m" "pip install $m"


* tmp=$(mktemp -d)
printf '.globl _start\n_start: li a0,1\n        j _start\n' > $tmp/t.S
if [ -n "$CC" ] && $CC -march=rv32im -mabi=ilp32 -nostdlib -nostartfiles -Wl,-Ttext=0x80000000 -o $tmp/t.elf $tmp/t.S 2>/dev/null; then
  ok "rv32im compile" "works"
  if command -v spike >/dev/null 2>&1; then
    timeout 2 spike --isa=rv32im --log-commits $tmp/t.elf >/dev/null 2>$tmp/log
    grep -q "0x" $tmp/log && ok "spike --log-commits" "produces a commit log" || bad "spike run" "no commit log produced"
  fi
else bad "rv32im compile" "compiler cannot build rv32 code"; fi
rm -rf $tmp
makes a temp folder, writes a simple 2 instruction program for continuous loops and compiles it w march=rv32im
.globl _start
_start: li a0,1
        j _start

checks if compile works by checking for .elf file path, if spike exists in path it runs using spike, checks for content in the log files, if not found calls bad
MISSING     spike run                    no commit log produced             
however if spike wasnt found+run then it hits a  bad "rv32im compile" "compiler cannot build rv32 code", following that temporary directory is removed