# ML-Directed Verification of a RISC-V Core

A UVM-style testbench for the open-source [Ibex](https://github.com/lowRISC/ibex) RISC-V core, built entirely on FOSS tools, with a **genetic algorithm** that steers test generation toward coverage closure and faster bug detection.

> **Status: work in progress.** Target completion: **7 Jan 2027**. Results below are marked TBD until measured. See [Status](#status).

## What this is

Standard constrained-random verification generates test programs from fixed, hand-tuned distributions. This project keeps that testbench and adds a feedback loop: a genetic algorithm adjusts the program generator's parameters ("knobs") between batches, using functional coverage from earlier runs as its only signal.

The CPU is a fixed artifact. Nothing here improves Ibex. The work is the verification environment, the reference-model checker, the coverage model, the bug-injection harness and the optimization loop.

Two things are measured against a plain random baseline, using the same generator and the same simulation budget:

1. **Coverage closure speed:** programs simulated to reach a given functional-coverage percentage.
2. **Bug detection speed:** programs simulated until the scoreboard first flags a mismatch, for each of 10 deliberately injected RTL bugs.

## Architecture

```mermaid
flowchart LR
    GA["GA optimizer<br/>(Python)"] -- knob vector --> GEN["Program generator<br/>knobs + seed -> RV32IM program"]
    GEN -- program image --> SEQ["Sequencer"]
    GEN -- same ELF --> SPIKE["Spike<br/>golden model"]
    subgraph UVM["UVM environment (pyuvm + cocotb)"]
        SEQ --> DRV["Driver<br/>instr/data memory, latency, irq"]
        DRV <--> DUT["DUT: Ibex RV32IM<br/>(Verilator)"]
        DUT -- RVFI --> MON["Monitor"]
        MON --> SB["Scoreboard"]
        MON --> COV["Coverage collector"]
    end
    SPIKE -- commit log --> SB
    SB -- mismatch = bug found --> RES["Results log"]
    COV -- bins hit --> RES
    RES -- rarity-weighted fitness --> GA
```

Data flow for one iteration:

1. The GA hands the generator a knob vector.
2. The generator emits a program; the same image goes to the testbench and, as an ELF, to Spike.
3. The driver acts as the core's instruction and data memory, with controllable latencies. Ibex runs; the monitor captures the RVFI retirement stream.
4. The scoreboard compares that stream with Spike's commit log and reports the first divergence.
5. The coverage collector turns the same stream into bin hits.
6. Bin hits become fitness. After a population is evaluated, the GA selects, crosses over and mutates.

## Toolchain

| Role | Tool |
|---|---|
| DUT | Ibex (RV32IM, RVFI enabled, pinned release tag: `TODO`) |
| Simulator | Verilator |
| Testbench | pyuvm + cocotb |
| Reference model | Spike (riscv-isa-sim) with `--log-commits` |
| Build | FuseSoC, RISC-V GCC toolchain |
| Generator, checker, coverage, GA | Python |

## Stimulus generator

Maps a knob vector (about 22 real-valued genes) plus a seed to a legal, terminating RV32IM program. Same knobs with a different seed give a different program, so randomness is preserved at the instruction level. The GA only moves the distribution being sampled.

Knobs include instruction-class weights, program length, dependency-distance bias, load-use density, operand corner-value probability, branch-taken bias, loop probability and depth, address locality, access-size mix, CSR/exception frequency, and driver-side instruction/data latency and interrupt rate.

Every program obeys: bounded loops, in-range branches and jumps, stores confined to a reserved data region, no reads of non-deterministic CSRs (`mcycle`, `minstret`, `misa`, `mhartid`).

## Functional coverage

A few hundred bins defined up front so 100% has a definite meaning. Groups: opcode class, operand corners, shifts, RAW hazards, load-use, branches, multi-cycle ops, memory access, register specials, control flow and system events. Modeled as Python counters keyed by bin name. The aim is a hard tail that random reaches slowly; if random hits everything in a few dozen programs, crosses are added.

## Bug injection

Ten RTL patches, each behind its own macro (`BUG_1` ... `BUG_10`) and built as a separate simulator. Difficulty ranges from easy (missing sign extension) to hard (a load-forwarding bug that needs a specific sequence plus data latency, and an interrupt during a multi-cycle divide). See `docs/design.pdf` for the full list.

The GA's fitness uses **coverage only**, never bug detection, because a real engineer does not know the bugs in advance.

## Genetic algorithm

| Component | Choice |
|---|---|
| Individual | one knob vector |
| Population | 20-30 |
| Evaluation | 3 programs per individual (different seeds), fitness averaged |
| Fitness | rarity-weighted coverage: each bin scores `1 / (1 + times hit so far)` |
| Selection | tournament (k = 3), elitism of top 2 |
| Crossover / mutation | uniform + blend on class weights; Gaussian noise, clipped |
| Exploration | about 20% random immigrants per generation |

Budget accounting is fair: every simulated program counts, including those used to evaluate GA individuals.

## Results

| Metric | Random | GA |
|---|---|---|
| Programs to 80% coverage | TBD | TBD |
| Programs to 90% coverage | TBD | TBD |
| Bugs detected (of 10) | TBD | TBD |
| Median programs-to-detect per bug | TBD | TBD |

Plots (median and IQR over 10+ seeds) will be in `experiments/results/`. All numbers will be reported as measured, including if the GA does not beat random.

## Status

- [x] Ibex builds and runs a program in Verilator with RVFI/trace output
- [x] Spike comparison with normalizer and first-mismatch report
- [x] Program generator with knobs (500 programs match Spike on the clean core)
- [ ] UVM environment, coverage model, random baseline curve
- [ ] 10 injected bugs and random detection table
- [ ] Genetic algorithm and multi-seed comparison
- [ ] Final plots, README results, reproducible run script

## Repository layout

```
rtl/          Ibex release (pinned) + bug patches (BUG_1..BUG_10)
adapter/      core-specific wrapper: instr/data ports, boot addr, irq, RVFI
tb/           interface, prog_item, sequence, sequencer, driver, monitor,
              agent, scoreboard, coverage, env, test
gen/          program generator (knob vector -> .hex/.elf), linker script
ref/          Spike wrapper, commit-log and RVFI normalizers
cov/          coverage bin definitions and merge scripts
opt/          random_search.py, ga.py, shared fitness code
experiments/  configs, results/*.json, plot scripts
docs/         design document, figures
```

## Quick start

```bash
# TODO: fill in once the pipeline works end to end
# 1. install toolchain (Verilator, RISC-V GCC, Spike, FuseSoC, pyuvm/cocotb)
# 2. build Ibex
# 3. run N random programs
# 4. run GA vs random experiment
```

## Limitations

- Bugs are **injected**, not discovered. Ibex is already heavily verified publicly, so the claim is detection speed on known bugs, not finding new ones.
- Coverage-guided search only helps for behavior the coverage model describes. Bugs outside it are not helped (random immigrants keep some unguided exploration alive).
- One core only. Core-specific code is isolated in the adapter, but only Ibex is implemented.
- Compressed instructions, PMP, I-cache and bit-manip are out of scope.
- The GA is not guaranteed to beat random. It only helps if knob settings measurably change which bins are hit.

## What I wrote vs. what I adapted

**Written by me:** the program generator, normalizers and Spike comparison, UVM-style testbench, coverage model, bug patches, GA and experiment scripts.

**Used as-is or adapted:**
- [Ibex](https://github.com/lowRISC/ibex) (lowRISC): the DUT and its `simple_system` example as the starting point
- [Spike / riscv-isa-sim](https://github.com/riscv-software-src/riscv-isa-sim): reference model
- [riscv-arch-test](https://github.com/riscv-non-isa/riscv-arch-test): sanity check of the setup
- Verilator, FuseSoC, cocotb, pyuvm

## License

TODO (choose one, e.g. Apache-2.0 to match Ibex). Ibex remains under its own license.
