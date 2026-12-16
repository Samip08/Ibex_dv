# Scripts

* `setup.sh` — Main setup script to initialize and build the repository from scratch after cloning.
* `versions.env` — Pinned operating versions of all dependencies used by `setup.sh` to rebuild the repository.
* `env.sh` — Sets up the shell environment for the current session.
* `check_env.sh` — Checks that all tools and dependencies have been successfully imported/installed.
* `build.sh` — Builds `Test_source.S` into `Test.elf` for Spike and Ibex simulations.
* `run.sh` — Runs the Ibex simulations after `Test.elf` is built.
* `compare.py` — Compares Ibex logs and Spike logs for the current `Test.elf` run. Make sure both logs are freshly generated from the current `Test.elf` run, otherwise you'll get multiple mismatches.
* `dasm_filter.py` — GTKWave filter script that replaces raw opcodes with instruction names.
* `ibex_view.gtkw` — Preset view configuration for opening GTKWave to debug.
* `wave.sh` — Opens GTKWave with the preset view for debugging.


# Ibex Assembly Workflow

### running compare.py:

ensure both the files trace_core_00000000.log and spike_commits.log are up according to current run

```bash

cd ~/ibex_dv/scripts
python3 compare.py --verbose

```
