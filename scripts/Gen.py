#!/usr/bin/env python3
"""Random ALU + mul/div + load/store + forward branch + bounded loop generator: fills the body of src/format.S and writes src/src/Test_source.S.

  python3 scripts/Gen.py                                    defaults: 200 instructions, arith/logic/branch = 50/50/50
  python3 scripts/Gen.py --arith 70 --logic 30 --branch 10  class knobs (relative weights, 0 turns a class off)
  python3 scripts/Gen.py --br-short 80 --br-med 15 --br-long 5   how far branches skip: 1-50, 51-100, 101-200
  python3 scripts/Gen.py --muldiv 40 --mem 0                mul/div and load/store knobs (defaults 20 and 30)
  python3 scripts/Gen.py --loop 0                           no loops (default weight 5)
  python3 scripts/Gen.py --w add=3,beq=4                    per-op weight inside its class (default 1, 0 disables)
  python3 scripts/Gen.py --seed 42                          reproduce (use the same knobs, see out/seeds.log)
"""
import argparse, random, re, sys
from datetime import datetime
from pathlib import Path

CLASSES = {
    "arith":  ["add", "sub", "slt", "sltu"],
    "logic":  ["and", "or", "xor", "sll", "srl", "sra"],
    "branch": ["beq", "bne", "blt", "bge", "bltu", "bgeu"],
    "muldiv": ["mul", "mulh", "mulhsu", "mulhu", "div", "divu", "rem", "remu"],
    "mem":    ["lb", "lbu", "lh", "lhu", "lw", "sb", "sh", "sw"],
}
MEM_SIZE = {"lb": 1, "lbu": 1, "sb": 1, "lh": 2, "lhu": 2, "sh": 2, "lw": 4, "sw": 4}
MEM_WORDS = 64                                              # scratch data all loads/stores stay inside (small, so they collide)
BASE_REG = 30                                               # points at the scratch data: random instructions never touch it
ALL_OPS = [op for ops in CLASSES.values() for op in ops]
SKIP = {"short": (1, 50), "med": (51, 100), "long": (101, 200)}   # instructions jumped over when a branch is taken
EXT = [0, 0xFFFFFFFF, 0x80000000, 0x7FFFFFFF, 1]            # values that break adders/comparators
LOOP_REG = 31                                               # loop counter: random instructions never write it
DST = [r for r in range(5, 31) if r not in (17, BASE_REG)]  # never touch ra/sp/gp/tp (x1-x4), a7 (x17, results pointer), BASE_REG or LOOP_REG
LOOP_ITER = 8                                               # a loop runs 2..LOOP_ITER times
LOOP_BODY = 10                                              # and holds 2..LOOP_BODY instructions (no nesting)
SRC = [0] + DST                                             # x0 is fine as a source
ROOT = Path(__file__).resolve().parent.parent
MARK = re.compile(r"^[ \t]*(?:#|//)[^\n]*(?:your code starts here|\.\.\. body)[^\n]*$", re.M | re.I)   # marker line in format.S, removed and replaced by the body


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--len", type=int, default=200, help="number of random instructions (default 200)")
    ap.add_argument("--ext", type=float, default=0.3, help="probability a start register gets an extreme value (default 0.3)")
    ap.add_argument("--arith", type=float, default=50, help="weight of add/sub/slt/sltu (default 50)")
    ap.add_argument("--logic", type=float, default=50, help="weight of and/or/xor/shifts (default 50)")
    ap.add_argument("--branch", type=float, default=50, help="weight of forward branches (default 50)")
    ap.add_argument("--muldiv", type=float, default=20, help="weight of mul/div/rem (default 20)")
    ap.add_argument("--mem", type=float, default=30, help="weight of loads/stores (default 30)")
    ap.add_argument("--loop", type=float, default=5, help="weight of starting a loop (default 5)")
    ap.add_argument("--br-short", type=float, default=80, help="weight of skipping 1-50 (default 80)")
    ap.add_argument("--br-med", type=float, default=15, help="weight of skipping 51-100 (default 15)")
    ap.add_argument("--br-long", type=float, default=5, help="weight of skipping 101-200 (default 5)")
    ap.add_argument("--w", default=None, help="per-op weights inside a class, e.g. add=3,beq=4")
    ap.add_argument("--seed", type=int, default=None, help="seed (random if omitted)")
    ap.add_argument("--template", type=Path, default=ROOT / "src/format.S")
    ap.add_argument("-o", "--out", type=Path, default=ROOT / "src/src/Test_source.S")
    a = ap.parse_args()

    op_w = {op: 1.0 for op in ALL_OPS}
    if a.w:
        for kv in a.w.split(","):
            op, w = kv.split("=")
            if op not in ALL_OPS:
                sys.exit(f"ERROR: unknown op '{op}' (choose from {', '.join(ALL_OPS)})")
            op_w[op] = float(w)

    class_w = {c: getattr(a, c) if any(op_w[o] for o in ops) else 0 for c, ops in CLASSES.items()}
    skip_w = [a.br_short, a.br_med, a.br_long]
    if min(*class_w.values(), a.loop, *skip_w, *op_w.values()) < 0:
        sys.exit("ERROR: weights cannot be negative")
    if not sum(class_w.values()):
        sys.exit("ERROR: every class is turned off")
    if class_w["branch"] and not sum(skip_w):
        sys.exit("ERROR: --br-short, --br-med and --br-long are all 0")

    if a.seed is None:
        a.seed = random.randrange(2**32)
    rng = random.Random(a.seed)

    # every usable register gets a known value, so nothing depends on what the boot code left behind
    body = [f"    # seed {a.seed}   len {a.len}   ext {a.ext}"]
    for r in DST:
        v = rng.choice(EXT) if rng.random() < a.ext else rng.getrandbits(32)
        body.append(f"    li   x{r}, {v:#010x}")

    words = [rng.choice(EXT) if rng.random() < a.ext else rng.getrandbits(32) for _ in range(MEM_WORDS)]
    body += ["    .pushsection .data", "    .balign 4", ".Lscratch:"]
    body += [f"    .word {w:#010x}" for w in words]
    body += ["    .popsection", f"    la   x{BASE_REG}, .Lscratch"]
    body.append(f"    li   x{LOOP_REG}, 0")                   # so jumping into a loop body just falls out of it
    labels = {}                                             # instruction index -> labels placed before it
    names, weights = list(class_w), list(class_w.values())
    loop_end = loop_name = None
    for i in range(a.len):
        for name in labels.pop(i, []):
            body.append(f"{name}:")
        if loop_end is None and rng.random() * (sum(weights) + a.loop) < a.loop:
            loop_end, loop_name = min(i + rng.randint(2, LOOP_BODY), a.len), f".Lloop{i}"
            body.append(f"    li   x{LOOP_REG}, {rng.randint(2, LOOP_ITER)}")
            body.append(f"{loop_name}:")
        cls = rng.choices(names, weights=weights)[0]
        op = rng.choices(CLASSES[cls], weights=[op_w[o] for o in CLASSES[cls]])[0]
        if cls == "branch":
            lo, hi = SKIP[rng.choices(list(SKIP), weights=skip_w)[0]]
            target = min(i + 1 + rng.randint(lo, hi), a.len)  # always forward, never past the end of the body
            name = f".Lbr{i}"
            labels.setdefault(target, []).append(name)
            body.append(f"    {op:<4} x{rng.choice(SRC)}, x{rng.choice(SRC)}, {name}")
        elif cls == "mem":
            size = MEM_SIZE[op]
            off = rng.randrange(0, MEM_WORDS * 4, size)     # aligned and inside the scratch data
            reg = rng.choice(SRC if op[0] == "s" else DST)
            body.append(f"    {op:<4} x{reg}, {off}(x{BASE_REG})")
        else:
            body.append(f"    {op:<4} x{rng.choice(DST)}, x{rng.choice(SRC)}, x{rng.choice(SRC)}")
        if loop_end == i + 1:
            body.append(f"    addi x{LOOP_REG}, x{LOOP_REG}, -1")
            body.append(f"    bgtz x{LOOP_REG}, {loop_name}")        # the only backward jump
            loop_end = None
    for name in labels.pop(a.len, []):
        body.append(f"{name}:")

    if not a.template.exists():
        alt = a.template.with_suffix(".s")
        if alt.exists():
            a.template = alt
        else:
            sys.exit(f"ERROR: template not found: {a.template}")
    tpl = a.template.read_text()
    if not MARK.search(tpl):
        sys.exit(f"ERROR: no 'your code starts here' / '... body / logic here ...' line found in {a.template}")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(MARK.sub(lambda _: "\n".join(body), tpl, count=1))
    print(f"wrote {a.out}  (seed {a.seed}, {a.len} instructions)")

    # append (never overwrite) one line per run, so any program can be regenerated later
    log = ROOT / "out/seeds.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    opts = (f"--seed {a.seed} --len {a.len} --ext {a.ext} --arith {a.arith:g} --logic {a.logic:g} --branch {a.branch:g} --muldiv {a.muldiv:g} --mem {a.mem:g} --loop {a.loop:g}"
            f" --br-short {a.br_short:g} --br-med {a.br_med:g} --br-long {a.br_long:g}") + (f" --w {a.w}" if a.w else "")
    with log.open("a") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {opts}\n")
    print(f"logged to {log}")


if __name__ == "__main__":
    main()