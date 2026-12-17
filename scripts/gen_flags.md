Gen.py flags
python3 scripts/Gen.py [flags]

Every flag is optional.

### Workflow

``` bash

cd ~/ibex-ml-dv/scripts
python3 Gen.py   #generates our Test_source.S

cd ~/ibex-ml-dv/src/src
make ARCH=rv32im_zicsr

cd ~/ibex-ml-dv/
~/ibex-ml-dv/scripts/run.sh ~/ibex-ml-dv/src/src/Test.elf

cd ~/ibex-ml-dv
ls -l src/src/Test.elf || ./scripts/build.sh src/src      # builds only if the ELF is missing
timeout 20 deps/ibex/examples/simple_system/spike-simple-system.sh -v src/src/Test.elf 2> out/spike_commits.log

cd ~/ibex-ml-dv/scripts
python3 compare.py

```

Flag	Default	What it does
--len N	200	Number of random body instructions (loop setup and counter instructions are extra)
--seed N	random	Recreates a program, given the same other settings and the same Gen.py and format.S
--ext P	0.3	Chance (0–1) that a register starts with an extreme value
--arith W	50	Weight of add sub slt sltu
--logic W	50	Weight of and or xor sll srl sra
--branch W	50	Weight of forward branches: beq bne blt bge bltu bgeu
--loop W	5	Weight of starting a loop (0 turns loops off)
--br-short W	80	Weight of branches skipping 1–50 instructions
--br-med W	15	Weight of branches skipping 51–100 instructions
--br-long W	5	Weight of branches skipping 101–200 instructions
--w op=W,...	1 each	Weight of single ops within their class (0 disables one)
--template PATH	src/format.S	Input template
-o PATH, --out PATH	src/src/Test_source.S	Output file
-h, --help		Shows the help text

Weights are relative to each other, not percentages.

Fixed settings

These have no flags. Edit them at the top of Gen.py.

Setting	Value	Meaning
LOOP_ITER	8	A loop runs 2 to 8 times
LOOP_BODY	10	A loop holds 2 to 10 instructions (fewer at the end of the program)
LOOP_REG	31	x31 is the loop counter; random instructions never write it
Examples
python3 scripts/Gen.py
python3 scripts/Gen.py --len 300 --branch 10 --loop 10
python3 scripts/Gen.py --loop 0
python3 scripts/Gen.py --w add=3,beq=4
python3 scripts/Gen.py --seed 42 --len 300
Seed log

Each run appends the date, time, seed and knob settings to out/seeds.log. To replay a program, copy the flags from its line. --template and --out are not logged.