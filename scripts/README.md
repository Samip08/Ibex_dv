# Scripts

* `setup.sh` — Main setup script to initialize and build the repository from scratch after cloning.
* `versions.env` — Pinned operating versions of all dependencies used by `setup.sh` to rebuild the repository.
* `env.sh` — Sets up the shell environment for the current session.
* `check_env.sh` — Checks that all tools and dependencies have been successfully imported/installed.
* `build.sh` — Builds `Test_source.S` into `Test.elf` for Spike and Ibex simulations.
* `run.sh` — Runs the Ibex simulations after `Test.elf` is built. Also handles the build-bug , makes a build compatile with bugs injected
* `compare.py` — Compares Ibex logs and Spike logs for the current `Test.elf` run. Make sure both logs are freshly generated from the current `Test.elf` run, otherwise you'll get multiple mismatches.
* `inject_bug.py`- injects a bug in the ibex core rtl(usually alu.sv), logs the bug and makes a duplicate so functioning core can be restored
* `build_bug.sh` - builds build-bug, run after inject_bug.py its a faulty core used to check for mismatches
* `gen_flags.md` - flags explorer for Gen.py, also how to run whole flow.
* `Gen.py` - follows `format.S` to generate new `Test_source.S`, seed is logged in `seeds.log`, currently features arithmetic, logical, load/store, branch and looping instructions
* `run_batch.py` - runs a batch of instructions through whole process, generate make incase BUG=1 restores rtl, injects bug, builds buggy sim, compares result from both, spike and ibex. sometimes inject_bugs injects bugs that arent possible so takes first 10 cases as trial if not mismatching finds a different bug to inject.



# Compare.py Workflow

### running compare.py:

ensure both the files trace_core_00000000.log and spike_commits.log are up according to current run

```bash

cd ~/ibex-ml-dv/scripts
python3 compare.py --verbose

```

# injecting bugs Workflow

### injecting bugs into rtl:

feed of what exactly changed is written to `injected_bugs.log`, alongside a copy is maintained to restore functioning rtl, bugs are made using `if BUG_TEST macro so if parameter BUG=1 is passed takes the buggy rtl. Have the Test.elf ready before injecting bugs.

```bash

cd ~/ibex-ml-dv
python3 scripts/inject_bug.py

```
### making a build-bug simulator:

removes previous build-bug simulator if exists and remakes the new ones with injected bugs into rtl, use this to simulate run with injected bugs

```bash

scripts/build_bug.sh

```

### Running and checking mismatches:

```bash

BUG=1 scripts/run.sh src/src/Test.elf
python3 scripts/compare.py

```

### Returning to normal workflow:

```bash

python3 scripts/inject_bug.py --restore
./scripts/setup.sh ibex            #optional incase orignal functioning build can't be recognized
~/ibex-ml-dv/scripts/run.sh ~/ibex-ml-dv/src/src/Test.elf           #following that you can have normal workflow to run simulation

```

# Running 500 source files

### running the BUG=1 case
wouldnt print mismatch for all 500 but a good chunk

``` bash

cd ~/ibex-ml-dv
source scripts/env.sh
BUG=1 python3 scripts/run_batch.py --n 500 --workers 8 --batch-seed 1 --sim-timeout 10 --prune-pass

```
for multiple bugs

```bash

BUG=1 python3 scripts/run_batch.py --n 500 --workers 8 --bugs 3 --batch-seed 3 --sim-timeout 10 --prune-pass

```

### return to normal flow

```bash

python3 scripts/inject_bug.py --restore
python3 scripts/run_batch.py --n 500 --workers 8 --batch-seed 1    # must print MATCH 500

```

