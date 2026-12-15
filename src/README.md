# Ibex Assembly Test Workflow

## 1. Load Assembly Code & Navigate to Source Directory

Load your assembly code in `Test_source.S`, then go to the source directory:

```bash
cd ~/ibex-ml-dv/src/src

```

## 2. Clean Previous Build Files & Build Current Run

Clean up previous make files and build for the current run (`.o`, `.d`, `.bin`, `.logs`, `.vmem`, `.elf`):

```bash
make clean       
make distclean
make ARCH=rv32im_zicsr

```

## 3. Clean Previous Trace Logs (Optional)

Clean up previous logs (may overwrite itself, not necessary):

```bash
cd ~/ibex-ml-dv
rm -f trace_core_*.log

```

## 4. Run Simulation

Run the simulation after the build/makefile step is done:

```bash
~/ibex-ml-dv/scripts/run.sh ~/ibex-ml-dv/src/src/Test.elf

```

## 5. Check Output

Check the simulation output log:

```bash
cat ~/ibex-ml-dv/out/ibex_simple_system.log

```