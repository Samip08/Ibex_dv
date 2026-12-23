#!/usr/bin/env python3
"""Random ALU (register and immediate) + mul/div + load/store + forward branch + bounded loop generator, with hazards and mul/div edge operands: fills the body of src/format.S and writes src/src/Test_source.S.

  python3 scripts/Gen.py                                    defaults: 500 instructions, arith/logic/branch = 50/50/25
  python3 scripts/Gen.py --arith 70 --logic 30 --branch 10  class knobs (relative weights, 0 turns a class off)
  python3 scripts/Gen.py --br-short 88 --br-med 8 --br-long 3 --br-xlong 1   branch skips: 1-50, 51-100, 101-200, 201-400
  python3 scripts/Gen.py --haz 0.8                          chance an operand is a just-written register (default 0.5)
  python3 scripts/Gen.py --md-edge 0.9                      chance a mul/div gets edge-case operands (default 0.5)
  python3 scripts/Gen.py --sh-edge 0.9                      chance a shift gets edge-case value and amount (default 0.5)
  python3 scripts/Gen.py --md-chain 0.9                     chance a mul/div is followed by a partner op and a use of its result (default 0.3)
  python3 scripts/Gen.py --loop-max 150 --loop-iter 20      longest loop body and most iterations (defaults 100, 16)
  python3 scripts/Gen.py --imm 60                           addi/andi/.../srai weight (default 30)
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
    "imm_alu": ["addi", "andi", "ori", "xori", "slti", "sltiu", "slli", "srli", "srai"],
}
IMM_EDGE = [0, 1, -1, 2, -2, 2046, 2047, -2047, -2048, 0x555, -0x556]     # 12-bit signed limits and patterns
MEM_SIZE = {"lb": 1, "lbu": 1, "sb": 1, "lh": 2, "lhu": 2, "sh": 2, "lw": 4, "sw": 4}
MEM_WORDS = 64                                              # scratch data all loads/stores stay inside (small, so they collide)
BASE_REG = 30                                               # points at the scratch data: random instructions never touch it
ALL_OPS = [op for ops in CLASSES.values() for op in ops]
SKIP = {"short": (1, 50), "med": (51, 100), "long": (101, 200), "xlong": (201, 400)}   # instructions jumped over when a branch is taken
EXT = [0, 1, 2, 0xFFFFFFFF, 0xFFFFFFFE, 0x80000000, 0x80000001, 0x7FFFFFFF, 0x7FFFFFFE,
       0xFFFF0000, 0x0000FFFF, 0xFFFF, 0x8000, 0xFFFF8000, 0x10000, 0xAAAAAAAA, 0x55555555]   # edge values
SH_AMT = [0, 1, 2, 15, 16, 17, 30, 31, 32, 33, 63, 0xFFFFFFE0, 0xFFFFFFFF, 0x80000000]     # only the low 5 bits count
SH_OPS = ("sll", "srl", "sra")
PARTNER = {"mul": "mulh", "mulh": "mul", "mulhsu": "mul", "mulhu": "mul", "div": "rem", "rem": "div", "divu": "remu", "remu": "divu"}
MD_PAIRS = [
    (0x80000000, 0xFFFFFFFF), (0x80000000, 1), (0x80000000, 2), (0x80000000, 0x80000000),     # most negative number
    (0, 0), (1, 0), (0xFFFFFFFF, 0), (0x80000000, 0), (0x7FFFFFFF, 0),                        # divide by zero
    (0xFFFFFFFF, 0xFFFFFFFF), (0xFFFFFFFF, 1), (0xFFFFFFFF, 2), (1, 0xFFFFFFFF),             # -1 signed, maximum unsigned
    (0x7FFFFFFF, 0xFFFFFFFF), (0x7FFFFFFF, 0x7FFFFFFF), (0x7FFFFFFF, 0x80000000), (0xFFFFFFFF, 0x80000000),
    (0xFFFFFFFF, 0x0000FFFF), (0xFFFFFFFF, 0xFFFF0000), (0x0000FFFF, 0x0000FFFF), (0xFFFF0000, 0x0000FFFF),
    (0xFFFF0000, 0xFFFF0000), (0x0000FFFF, 0x00010000), (0x00008000, 0x00008000),             # halfword boundaries
    (7, 0xFFFFFFFE), (0xFFFFFFF9, 2), (0xFFFFFFF9, 0xFFFFFFFE), (0, 0xFFFFFFFF)]             # remainder sign, zero dividend
LOOP_REG = 31                                               # loop counter: random instructions never write it
ADDR_REG = 29                                               # holds computed addresses for address-dependency hazards
DST = [r for r in range(5, 29) if r != 17]                  # never touch ra/sp/gp/tp (x1-x4), a7 (x17, results pointer) or x29-x31
MAX_REACH = 900                                             # words; a branch reaches +-1024, so labels are forced before that
MAX_BODY_WORDS = 8000                                       # 32 KB of code
MAX_CYCLES = 80000                                          # worst-case run time, under inject_bug.py's 100000 watchdog
SRC = [0] + DST                                             # x0 is fine as a source
ROOT = Path(__file__).resolve().parent.parent
MARK = re.compile(r"^[ \t]*(?:#|//)[^\n]*(?:your code starts here|\.\.\. body)[^\n]*$", re.M | re.I)   # marker line in format.S, removed and replaced by the body


def edge(rng):
    """A value from the fixed edge list, or one next to a power of two, positive or negative."""
    if rng.random() < 0.6:
        return rng.choice(EXT)
    v = (1 << rng.randrange(32)) + rng.choice([-1, 0, 1])
    return (v if rng.random() < 0.5 else -v) & 0xFFFFFFFF


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--len", type=int, default=500, help="number of random instructions (default 500)")
    ap.add_argument("--ext", type=float, default=0.3, help="probability a start register gets an extreme value (default 0.3)")
    ap.add_argument("--arith", type=float, default=50, help="weight of add/sub/slt/sltu (default 50)")
    ap.add_argument("--logic", type=float, default=50, help="weight of and/or/xor/shifts (default 50)")
    ap.add_argument("--branch", type=float, default=25, help="weight of forward branches (default 25)")
    ap.add_argument("--imm", dest="imm_alu", type=float, default=30, help="weight of ALU immediate ops (default 30)")
    ap.add_argument("--muldiv", type=float, default=20, help="weight of mul/div/rem (default 20)")
    ap.add_argument("--mem", type=float, default=30, help="weight of loads/stores (default 30)")
    ap.add_argument("--loop", type=float, default=5, help="weight of starting a loop (default 5)")
    ap.add_argument("--br-short", type=float, default=88, help="weight of skipping 1-50 (default 88)")
    ap.add_argument("--br-med", type=float, default=8, help="weight of skipping 51-100 (default 8)")
    ap.add_argument("--br-long", type=float, default=3, help="weight of skipping 101-200 (default 3)")
    ap.add_argument("--br-xlong", type=float, default=1, help="weight of skipping 201-400 (default 1)")
    ap.add_argument("--haz", type=float, default=0.5, help="probability of a data/address hazard (default 0.5)")
    ap.add_argument("--md-edge", type=float, default=0.5, help="probability a mul/div gets edge operands (default 0.5)")
    ap.add_argument("--sh-edge", type=float, default=0.5, help="probability a shift gets edge operands (default 0.5)")
    ap.add_argument("--md-chain", type=float, default=0.3, help="probability of a partner mul/div plus a use of the result (default 0.3)")
    ap.add_argument("--loop-max", type=int, default=100, help="longest loop body in instructions (default 100)")
    ap.add_argument("--loop-iter", type=int, default=16, help="most iterations of a loop (default 16)")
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
    skip_w = [a.br_short, a.br_med, a.br_long, a.br_xlong]
    if min(*class_w.values(), a.loop, *skip_w, *op_w.values()) < 0:
        sys.exit("ERROR: weights cannot be negative")
    if not sum(class_w.values()):
        sys.exit("ERROR: every class is turned off")
    if class_w["branch"] and not sum(skip_w):
        sys.exit("ERROR: --br-short, --br-med, --br-long and --br-xlong are all 0")

    if a.loop_max < 2 or a.loop_iter < 2:
        sys.exit("ERROR: --loop-max and --loop-iter must be at least 2")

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
    labels = {}                                             # instruction index -> [(label, word of the branch)]
    names, weights = list(class_w), list(class_w.values())
    recent = []                                             # last two registers written
    last_off = None                                         # offset of the last store
    loop = None                                             # open loop: end, name, start word, li line, start cycles, continues
    words_out = cycles = 0                                  # code size so far and worst-case run time

    def emit(text, size=1, cost=1):
        nonlocal words_out, cycles
        body.append(f"    {text}")
        words_out += size
        cycles += cost

    def src():
        if recent and rng.random() < a.haz:
            return recent[-1] if rng.random() < 0.75 else recent[0]
        return rng.choice(SRC)

    def dst():
        if recent and rng.random() < a.haz / 4:             # write-after-write
            return recent[-1]
        return rng.choice(DST)

    def wrote(r):
        recent.append(r)
        del recent[:-2]

    done = a.len
    deck = []                                               # edge pairs not used yet
    for i in range(a.len):
        if loop is None and cycles > MAX_CYCLES - 500:       # run-time budget used up: stop here
            done = i
            break
        # place labels that are due, or that are about to go out of branch range
        for target in sorted(labels):
            for name, at in labels[target][:]:
                if target <= i or words_out - at >= MAX_REACH:
                    body.append(f"{name}:")
                    labels[target].remove((name, at))
        if loop is None and cycles < MAX_CYCLES // 2 and rng.random() * (sum(weights) + a.loop) < a.loop:
            n = rng.randint(2, a.loop_iter)
            emit(f"li   x{LOOP_REG}, {n}", 2, 2)
            loop = dict(end=min(i + rng.randint(2, a.loop_max), a.len), name=f".Lloop{i}", word=words_out,
                        li=len(body) - 1, n=n, cycles=cycles, cont=[])
            body.append(f"{loop['name']}:")
        cls = rng.choices(names, weights=weights)[0]
        op = rng.choices(CLASSES[cls], weights=[op_w[o] for o in CLASSES[cls]])[0]
        if cls == "branch":
            lo, hi = SKIP[rng.choices(list(SKIP), weights=skip_w)[0]]
            target = min(i + 1 + rng.randint(lo, hi), a.len)  # always forward, never past the end of the body
            name = f".Lbr{i}"
            if loop and target >= loop["end"]:              # never leave a loop early: jump to its counter update
                loop["cont"].append(name)
            else:
                labels.setdefault(target, []).append((name, words_out))
            emit(f"{op:<4} x{src()}, x{src()}, {name}", 1, 3)
        elif cls == "mem":
            size = MEM_SIZE[op]
            store = op[0] == "s"
            off = rng.randrange(0, MEM_WORDS * 4, size)     # aligned and inside the scratch data
            base = BASE_REG
            if recent and rng.random() < a.haz / 3:         # address depends on the previous result
                emit(f"andi x{ADDR_REG}, x{recent[-1]}, {MEM_WORDS * 4 - size}")   # mask keeps it aligned and in range
                emit(f"add  x{ADDR_REG}, x{ADDR_REG}, x{BASE_REG}")
                base, off = ADDR_REG, 0
            elif not store and last_off is not None and rng.random() < a.haz:
                off = last_off - last_off % size            # read back what was just stored
            reg = src() if store else dst()
            emit(f"{op:<4} x{reg}, {off}(x{base})", 1, 4)
            if store:
                last_off = off if base == BASE_REG else None
            else:
                wrote(reg)
        elif cls == "muldiv":
            if rng.random() < a.md_edge:
                rs1, rs2 = rng.sample(DST, 2)
                if rng.random() < 0.7:                      # deal every listed pair once before any repeats
                    if not deck:
                        deck = rng.sample(MD_PAIRS, len(MD_PAIRS))
                    v1, v2 = deck.pop()
                else:
                    v1, v2 = edge(rng), edge(rng)
                emit(f"li   x{rs1}, {v1:#010x}", 2, 2)
                if rng.random() < 0.1:
                    rs2 = rs1                               # one register as both operands: x / x, x * x
                else:
                    emit(f"li   x{rs2}, {v2:#010x}", 2, 2)
            else:
                rs1, rs2 = src(), src()
            rd = dst()
            emit(f"{op:<4} x{rd}, x{rs1}, x{rs2}", 1, 5 if op.startswith("mul") else 40)
            wrote(rd)
            if rng.random() < a.md_chain:
                other = PARTNER[op]                         # same operands: high/low half, quotient/remainder
                if op_w[other]:
                    rd2 = rng.choice([r for r in DST if r not in (rd, rs1, rs2)])
                    emit(f"{other:<4} x{rd2}, x{rs1}, x{rs2}", 1, 5 if other.startswith("mul") else 40)
                    wrote(rd2)
                use = rng.choices(CLASSES["muldiv"], weights=[op_w[o] for o in CLASSES["muldiv"]])[0]
                rd3 = dst()
                emit(f"{use:<4} x{rd3}, x{rd}, x{recent[-1]}", 1, 5 if use.startswith("mul") else 40)
                wrote(rd3)
        elif cls == "imm_alu":
            if op in ("slli", "srli", "srai"):
                if rng.random() < a.sh_edge:
                    rs1 = rng.choice(DST)
                    emit(f"li   x{rs1}, {edge(rng):#010x}", 2, 2)
                    imm = rng.choice([0, 1, 15, 16, 30, 31])
                else:
                    rs1, imm = src(), rng.randrange(32)
            else:
                rs1 = src()
                imm = rng.choice(IMM_EDGE) if rng.random() < a.ext else rng.randint(-2048, 2047)
            rd = dst()
            emit(f"{op:<4} x{rd}, x{rs1}, {imm}")
            wrote(rd)
        else:
            if op in SH_OPS and rng.random() < a.sh_edge:
                rs1, rs2 = rng.sample(DST, 2)
                emit(f"li   x{rs1}, {edge(rng):#010x}", 2, 2)
                emit(f"li   x{rs2}, {rng.choice(SH_AMT):#010x}", 2, 2)
                rd = dst()
            else:
                rs1, rs2, rd = src(), src(), dst()
            emit(f"{op:<4} x{rd}, x{rs1}, x{rs2}")
            wrote(rd)
        if loop:
            cost = cycles - loop["cycles"] + 4              # one pass, including counter update and branch back
            too_slow = loop["cycles"] + 2 * cost >= MAX_CYCLES * 3 // 4
            if loop["end"] == i + 1 or words_out - loop["word"] >= MAX_REACH or too_slow:
                for name in loop["cont"]:
                    body.append(f"{name}:")
                emit(f"addi x{LOOP_REG}, x{LOOP_REG}, -1")
                emit(f"bgtz x{LOOP_REG}, {loop['name']}", 1, 3)     # the only backward jump
                n = max(2, min(loop["n"], (MAX_CYCLES * 3 // 4 - loop["cycles"]) // cost))
                body[loop["li"]] = f"    li   x{LOOP_REG}, {n}"
                cycles = loop["cycles"] + n * cost
                loop = None
    for target in sorted(labels):
        for name, _ in labels[target]:
            body.append(f"{name}:")
    if words_out > MAX_BODY_WORDS or cycles > MAX_CYCLES:
        sys.exit(f"ERROR: program too big ({words_out} words, {cycles} worst-case cycles), lower --len")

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
    print(f"wrote {a.out}  (seed {a.seed}, {done} instructions)")
    if done < a.len:
        print(f"NOTE: stopped at {done} of {a.len} instructions to stay within {MAX_CYCLES} cycles")

    # append (never overwrite) one line per run, so any program can be regenerated later
    log = ROOT / "out/seeds.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    opts = (f"--seed {a.seed} --len {a.len} --ext {a.ext} --arith {a.arith:g} --logic {a.logic:g} --branch {a.branch:g} --imm {a.imm_alu:g} --muldiv {a.muldiv:g} --mem {a.mem:g} --loop {a.loop:g}"
            f" --br-short {a.br_short:g} --br-med {a.br_med:g} --br-long {a.br_long:g} --br-xlong {a.br_xlong:g}"
            f" --haz {a.haz:g} --md-edge {a.md_edge:g} --sh-edge {a.sh_edge:g} --md-chain {a.md_chain:g} --loop-max {a.loop_max} --loop-iter {a.loop_iter}") + (f" --w {a.w}" if a.w else "")
    with log.open("a") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {opts}\n")
    print(f"logged to {log}")


if __name__ == "__main__":
    main()