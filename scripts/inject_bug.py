#!/usr/bin/env python3
"""Inject random bugs into Ibex RTL, wrapped in `ifdef BUG_TEST.

  python3 inject_bug.py              one bug in the datapath (programs should still finish)
  python3 inject_bug.py --count 2    two bugs in one go
  python3 inject_bug.py --wild       also allow control logic / decoder / etc. (the core may crash or hang)
  python3 inject_bug.py --seed 7     reproducible pick
  python3 inject_bug.py --restore    put every modified file back to the original
  python3 inject_bug.py --file deps/ibex/rtl/ibex_alu.sv   limit the pick to given file(s)

Default (safe) mode only touches ibex_alu / ibex_multdiv_fast / ibex_load_store_unit, skips control-style
signals (valid, req, state, compare results, ...) and skips bitmanip (RV32B) logic, which the rv32imc build
does not contain. Bugs stack across runs. Every bug is appended to out/injected_bugs.log.
Then run scripts/build_bug.sh (separate sim with BUG_TEST defined) and use BUG=1 scripts/run.sh."""
import argparse, random, re, shutil, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RTL = ROOT / "deps/ibex/rtl"
LOG = ROOT / "out/injected_bugs.log"

SAFE_POOL = ["ibex_alu.sv", "ibex_multdiv_fast.sv", "ibex_load_store_unit.sv"]
WILD_POOL = SAFE_POOL + ["ibex_branch_predict.sv", "ibex_multdiv_slow.sv", "ibex_decoder.sv",
                         "ibex_compressed_decoder.sv", "ibex_controller.sv", "ibex_ex_block.sv",
                         "ibex_id_stage.sv", "ibex_if_stage.sv", "ibex_csr.sv", "ibex_wb_stage.sv",
                         "ibex_prefetch_buffer.sv", "ibex_fetch_fifo.sv", "ibex_core.sv"]

# (regex, replacement): operator swaps, only on single-line `assign ...;` statements
SWAPS = [
    (r"(?<=\s)&(?=\s)", "|"),
    (r"(?<=\s)\|(?=\s)", "&"),
    (r"(?<=\s)\^(?=\s)", "|"),
    (r"(?<=\s)\+(?=\s)", "-"),
    (r"(?<=\s)-(?=\s)", "+"),
    (r"==", "!="),
    (r"!=", "=="),
    (r"&&", "||"),
    (r"\|\|", "&&"),
    (r"(?<!<)<<(?!<)", ">>"),
    (r"(?<!>)>>(?!>)", "<<"),
]
ASSIGN = re.compile(r"^\s*assign\b[^;]*;\s*$")
# bitmanip logic: not present in an rv32imc core, a bug there can never show
DEAD = re.compile(r"clmul|bitcnt|butterfly|shuffle|zbe_|bfp|\brev\b|rotat|zbb|zba|zbc|zbs|crc|"
                  r"sh[123]add|xperm|RV32B|\bmin_|\bmax_")
# control-style targets: bugs here tend to crash or hang the core (safe mode skips them)
CONTROL = re.compile(r"valid|ready|req|gnt|_en\b|_we|stall|busy|state|count|ctrl|err|illegal|misalign|"
                     r"equal|greater|cmp|compar|branch|jump|pc_|fetch|halt|flush|wfi|irq|debug")


def candidates(lines, wild):
    """-> list of (line index, start, end, replacement); skips BUG_TEST blocks, dead RV32B blocks, filtered lines"""
    out, skip, dead, depth = [], False, False, 0
    for i, line in enumerate(lines):
        t = line.strip()
        if t.startswith("`ifdef BUG_TEST"):
            skip = True
            continue
        if skip:
            if t.startswith("`endif"):
                skip = False
            continue
        code = line.rstrip("\r\n").split("//")[0]
        opens = len(re.findall(r"\bbegin\b", code))
        closes = len(re.findall(r"\bend\b", code))
        if dead:                                             # inside an `if (RV32B ...) begin ... end` block
            depth += opens - closes
            if depth <= 0:
                dead = False
            continue
        if "RV32B" in code and opens:
            depth = opens - closes
            dead = depth > 0
            continue
        if not ASSIGN.match(code) or DEAD.search(code):
            continue
        if not wild and CONTROL.search(code.split("=", 1)[0]):
            continue
        rhs = code.index("=") + 1                            # never touch the assign target
        for pat, rep in SWAPS:
            for m in re.finditer(pat, code[rhs:]):
                before = code[rhs: rhs + m.start()]
                if before.count("[") > before.count("]"):    # leave index/width expressions alone
                    continue
                out.append((i, rhs + m.start(), rhs + m.end(), rep))
    return out


def log(text):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as fh:                               # append, never overwrite
        fh.write(text)


def restore():
    n = 0
    for b in sorted(RTL.glob("*.orig")):
        shutil.copy(b, b.with_suffix(""))
        b.unlink()
        print(f"restored {b.with_suffix('').name}")
        n += 1
    if n:
        log(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] RESTORED {n} file(s) to original\n\n")
    else:
        print("nothing to restore")


def inject_one(rng, files, wild):
    options = []
    for f in files:
        if not f.exists():
            continue
        lines = f.read_text().splitlines(keepends=True)
        c = candidates(lines, wild)
        if c:
            options.append((f, lines, c))
    if not options:
        return None
    f, lines, cands = rng.choice(options)
    i, s, e, rep = rng.choice(cands)

    base = lines[i].rstrip("\r\n")
    nl = lines[i][len(base):] or "\n"
    cpos = base.find("//")
    code_end = cpos if cpos != -1 else len(base)
    mutated = base[:s] + rep + base[e:code_end] + base[code_end:]

    backup = f.with_name(f.name + ".orig")
    if not backup.exists():
        shutil.copy(f, backup)                               # keep the pristine copy for --restore

    lines[i] = f"`ifdef BUG_TEST{nl}{mutated}{nl}`else{nl}{base}{nl}`endif{nl}"
    f.write_text("".join(lines))

    shown = f.relative_to(ROOT) if f.is_relative_to(ROOT) else f
    entry = (f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {shown}:{i + 1}\n"
             f"  before: {base.strip()}\n  after : {mutated.strip()}\n\n")
    log(entry)
    return entry


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", type=Path, action="append", help="limit the pick to this RTL file (repeatable)")
    ap.add_argument("--count", type=int, default=1, help="number of bugs to inject (default 1)")
    ap.add_argument("--wild", action="store_true", help="allow control logic and all modules (may crash/hang the core)")
    ap.add_argument("--seed", type=int, default=None, help="seed for a reproducible pick")
    ap.add_argument("--restore", action="store_true", help="restore all modified files and exit")
    a = ap.parse_args()

    if a.restore:
        restore()
        return

    pool = WILD_POOL if a.wild else SAFE_POOL
    files = a.file or [RTL / n for n in pool]
    rng = random.Random(a.seed)
    done = 0
    for _ in range(max(1, a.count)):
        entry = inject_one(rng, files, a.wild)
        if entry is None:
            print("no more mutable lines found" if done else "ERROR: no mutable line found in any file")
            if not done:
                sys.exit(1)
            break
        print(entry.rstrip())
        done += 1
    print(f"{done} bug(s) injected, logged to {LOG}")
    print("now run scripts/build_bug.sh, then BUG=1 scripts/run.sh <elf>")


if __name__ == "__main__":
    main()