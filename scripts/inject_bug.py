#!/usr/bin/env python3
"""Inject random bugs into Ibex RTL, wrapped in `ifdef BUG_TEST.

  python3 inject_bug.py                one bug of a random kind
  python3 inject_bug.py --kind branch  arith | branch | lsu | control
  python3 inject_bug.py --count 2      two bugs in one go
  python3 inject_bug.py --seed 7       reproducible pick
  python3 inject_bug.py --restore      put every modified file back to the original
  python3 inject_bug.py --file deps/ibex/rtl/ibex_alu.sv   limit the pick to given file(s)
  python3 inject_bug.py --list         show every line a bug could land on (changes nothing)
  python3 inject_bug.py --no-caps      ignore scripts/capabilities.json (old behaviour: all of POOL)

Which files and lines are eligible comes from scripts/capabilities.json: only RTL that the instruction
classes Gen.py generates can reach, minus lines that never show in the trace.

A watchdog is added to the simple_system top (buggy build only): after MAX_CYCLES the sim calls $finish, so a
core stuck in a loop, a stall or an out-of-bounds trap storm still ends by itself with a trace to compare.
Bugs stack across runs. Every bug is appended to out/injected_bugs.log.
Then run scripts/build_bug.sh (separate sim with BUG_TEST defined) and use BUG=1 scripts/run.sh."""
import argparse, importlib.util, json, random, re, shutil, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RTL = ROOT / "deps/ibex/rtl"
LOG = ROOT / "out/injected_bugs.log"
CAPS = ROOT / "scripts/capabilities.json"

TOP = ROOT / "deps/ibex/examples/simple_system/rtl/ibex_simple_system.sv"
MAX_CYCLES = 100000                                          # clean programs need a few hundred to a few thousand

POOL = ["ibex_alu.sv", "ibex_multdiv_fast.sv", "ibex_load_store_unit.sv", "ibex_decoder.sv",
        "ibex_compressed_decoder.sv", "ibex_controller.sv", "ibex_ex_block.sv", "ibex_id_stage.sv",
        "ibex_if_stage.sv", "ibex_cs_registers.sv", "ibex_wb_stage.sv", "ibex_prefetch_buffer.sv",
        "ibex_fetch_fifo.sv", "ibex_core.sv"]
KINDS = ["arith", "branch", "lsu", "control"]
BRANCH = re.compile(r"branch|jump|cmp|compar|equal|greater|pc_")


def kind_of(path, line):
    if BRANCH.search(line):
        return "branch"
    if path.name == "ibex_load_store_unit.sv":
        return "lsu"
    if path.name in ("ibex_alu.sv", "ibex_multdiv_fast.sv"):
        return "arith"
    return "control"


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
# single-line blocking assignments in always blocks: where most divider and shifter logic lives
PROC = re.compile(r"^\s*(?:\w+(?:\s*,\s*\w+)*\s*:\s*)?\w+(?:\[[^\]]*\])?\s*=(?!=)[^;]*;\s*$")
PROC_FILES = ("ibex_alu.sv", "ibex_multdiv_fast.sv")
# blocks this configuration does not build: no writeback stage, fast (not single-cycle) multiplier
OFF = re.compile(r"\bif\s*\(\s*(?:WritebackStage|RV32M\s*==\s*RV32MSingleCycle)\s*\)")
# bitmanip logic: not present in an rv32imc core, a bug there can never show
DEAD = re.compile(r"clmul|bitcnt|butterfly|shuffle|zbe_|bfp|\brev\b|rotat|zbb|zba|zbc|zbs|crc|"
                  r"sh[123]add|xperm|RV32B|\bmin_|\bmax_|rf_ren_|perf_")   # rf_ren_: writeback stage only; perf_: counters, not in the trace
DENY = None                                                  # extra filter from capabilities.json (set by load_caps)
def candidates(lines, proc=False):
    """-> list of (line index, start, end, replacement); skips BUG_TEST blocks, dead RV32B blocks, filtered lines"""
    out, skip, dead, depth, wb = [], False, False, 0, 0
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
        if wb:                                               # inside a block that is not built (see OFF)
            if wb == 1 and re.search(r"\bend\s+else\b", code):
                wb = 0                                       # the else branch is built
            else:
                wb += opens - closes
            continue
        if OFF.search(code) and opens > closes:
            wb = opens - closes
            continue
        if dead:                                             # inside an `if (RV32B ...) begin ... end` block
            depth += opens - closes
            if depth <= 0:
                dead = False
            continue
        if "RV32B" in code and opens:
            depth = opens - closes
            dead = depth > 0
            continue
        if not (ASSIGN.match(code) or (proc and PROC.match(code))) or DEAD.search(code) or (DENY and DENY.search(code)):
            continue
        rhs = code.index("=") + 1                            # never touch the assign target
        for pat, rep in SWAPS:
            for m in re.finditer(pat, code[rhs:]):
                before = code[rhs: rhs + m.start()]
                if before.count("[") > before.count("]"):    # leave index/width expressions alone
                    continue
                out.append((i, rhs + m.start(), rhs + m.end(), rep))
    return out


def check_generator(gen):
    """Warn when capabilities.json and scripts/Gen.py disagree about what gets generated."""
    try:
        spec = importlib.util.spec_from_file_location("gen_check", ROOT / "scripts/Gen.py")
        g = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(g)
        real = g.CLASSES
    except Exception as e:
        print(f"WARNING: could not read CLASSES from scripts/Gen.py ({e}), skipping the capabilities check")
        return
    for c, ops in real.items():
        v = gen.get(c)
        if not v or not v.get("enabled"):
            print(f"WARNING: Gen.py generates class '{c}' but capabilities.json has it off, so its RTL gets no bugs")
        elif sorted(v["ops"]) != sorted(ops):
            print(f"WARNING: capabilities.json ops for '{c}' differ from Gen.py: {sorted(set(v['ops']) ^ set(ops))}")
    for c, v in gen.items():
        if v.get("enabled") and c not in real:
            print(f"WARNING: capabilities.json enables '{c}' but Gen.py cannot generate it, so bugs there would never be seen")


def load_caps():
    """Read scripts/capabilities.json. -> RTL files the enabled generator classes can reach; also sets DENY."""
    global DENY
    caps = json.loads(CAPS.read_text())
    gen, bugs = caps["generator"], caps["bugs"]
    on = [c for c, v in gen.items() if v.get("enabled")]
    names = []
    for c in on:
        if c not in bugs["rtl_files"]:
            print(f"WARNING: capabilities.json: class '{c}' is enabled but has no entry in bugs.rtl_files")
        names += [n for n in bugs["rtl_files"].get(c, []) if n not in names]
    if bugs.get("deny"):
        DENY = re.compile("|".join(f"(?:{d['regex']})" for d in bugs["deny"]), re.I)
    check_generator(gen)
    print(f"capabilities: Gen.py classes [{', '.join(on)}] -> bugs only in {', '.join(names)}")
    return [RTL / n for n in names]


def list_options(files, kind):
    """Print every line a bug could land on (one entry per line, whatever the number of swaps). Changes nothing."""
    n = 0
    for f in files:
        if not f.exists():
            continue
        lines = f.read_text().splitlines(keepends=True)
        for i in sorted({c[0] for c in candidates(lines, f.name in PROC_FILES)}):
            k = kind_of(f, lines[i].split("//")[0])
            if kind in (None, k):
                print(f"{f.name}:{i + 1} [{k}] {lines[i].strip()[:140]}")
                n += 1
    print(f"{n} mutable line(s)")


def log(text):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as fh:                               # append, never overwrite
        fh.write(text)


def restore():
    n = 0
    for b in sorted([*RTL.glob("*.orig"), *TOP.parent.glob("*.orig")]):
        shutil.copy(b, b.with_suffix(""))
        b.unlink()
        print(f"restored {b.with_suffix('').name}")
        n += 1
    if n:
        log(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] RESTORED {n} file(s) to original\n\n")
    else:
        print("nothing to restore")


def add_watchdog():
    """Put a cycle limit in the simple_system top, under BUG_TEST so the clean build is unchanged."""
    text = TOP.read_text()
    if "bug_wd_cycles" in text:
        return
    end = text.rfind("endmodule")
    if end < 0 or "clk_sys" not in text or "rst_sys_n" not in text:
        sys.exit(f"ERROR: cannot add the watchdog to {TOP}")
    shutil.copy(TOP, TOP.with_name(TOP.name + ".orig"))
    block = f"""`ifdef BUG_TEST
  logic [31:0] bug_wd_cycles;
  always_ff @(posedge clk_sys or negedge rst_sys_n) begin
    if (!rst_sys_n) begin
      bug_wd_cycles <= 32'd0;
    end else begin
      bug_wd_cycles <= bug_wd_cycles + 32'd1;
      if (bug_wd_cycles == 32'd{MAX_CYCLES}) begin
        $display("WATCHDOG: cycle limit reached, stopping the buggy sim");
        $finish;
      end
    end
  end
`endif
"""
    TOP.write_text(text[:end] + block + text[end:])


def inject_one(rng, files, kind):
    options = {}                                             # kind -> [(file, lines, candidate)]
    for f in files:
        if not f.exists():
            continue
        lines = f.read_text().splitlines(keepends=True)
        for c in candidates(lines, f.name in PROC_FILES):
            k = kind_of(f, lines[c[0]].split("//")[0])
            if kind in (None, k):
                options.setdefault(k, []).append((f, lines, c))
    if not options:
        return None
    if DENY:                                                 # capabilities mode: the pool is small and on target, so every candidate is equally likely
        k, (f, lines, (i, s, e, rep)) = rng.choice([(kk, o) for kk, v in options.items() for o in v])
    else:
        k = rng.choice(sorted(options))                      # kind first, so every kind gets a fair share
        f, lines, (i, s, e, rep) = rng.choice(options[k])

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
    entry = (f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {shown}:{i + 1} [{k}]\n"
             f"  before: {base.strip()}\n  after : {mutated.strip()}\n\n")
    log(entry)
    return entry


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file", type=Path, action="append", help="limit the pick to this RTL file (repeatable)")
    ap.add_argument("--count", type=int, default=1, help="number of bugs to inject (default 1)")
    ap.add_argument("--kind", choices=KINDS, help="only this kind of bug (default: random)")
    ap.add_argument("--seed", type=int, default=None, help="seed for a reproducible pick")
    ap.add_argument("--restore", action="store_true", help="restore all modified files and exit")
    ap.add_argument("--no-caps", action="store_true", help="ignore scripts/capabilities.json (old behaviour)")
    ap.add_argument("--list", action="store_true", help="print the mutable lines that would be offered, change nothing")
    a = ap.parse_args()

    if a.restore:
        restore()
        return

    files = a.file
    if not a.no_caps and CAPS.exists():
        caps_files = load_caps()
        files = files or caps_files
    files = files or [RTL / n for n in POOL]
    if a.list:
        list_options(files, a.kind)
        return
    add_watchdog()
    rng = random.Random(a.seed)
    done = 0
    for _ in range(max(1, a.count)):
        entry = inject_one(rng, files, a.kind)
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