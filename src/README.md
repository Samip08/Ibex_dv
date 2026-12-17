# Ibex Assembly Workflow

### entering required distro:

```bash
wsl -d Ubuntu-24.04
```

### entering venv:

```bash
cd ~/ibex-ml-dv
source ~/ibex-ml-dv/venv/bin/activate
source scripts/env.sh
```

### 1. Load Assembly Code & Navigate to Source Directory

Load your assembly code in `Test_source.S`, then go to the source directory:

```bash
cd ~/ibex-ml-dv/src/src

```

### 2. Clean Previous Build Files & Build Current Run

Clean up previous make files and build for the current run (`.o`, `.d`, `.bin`, `.logs`, `.vmem`, `.elf`):

```bash
make clean       
make distclean
make ARCH=rv32im_zicsr

```

### 3. Run Simulation

Run the simulation after the build/makefile step is done:

```bash
~/ibex-ml-dv/scripts/run.sh ~/ibex-ml-dv/src/src/Test.elf

```

### Check Output(optional)

Log of the run is available in out/trace_core_00000000.log
Check the simulation output log:

```bash
cat ~/ibex-ml-dv/out/ibex_simple_system.log

```

# Spike Assembly workflow

### 1. Run Simulation

Same Test.elf file can be used for running simulations on spike:

```bash
cd ~/ibex-ml-dv
ls -l src/src/Test.elf || ./scripts/build.sh src/src      # builds only if the ELF is missing
timeout 20 deps/ibex/examples/simple_system/spike-simple-system.sh -v src/src/Test.elf 2> out/spike_commits.log

```