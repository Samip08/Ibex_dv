#!/usr/bin/env python3
"""Compare a Spike commit log with an Ibex trace.
Every run writes out/compare.log (all mismatches, disassembled, registers from both).
Exit 0 = match, 1 = mismatch."""
import argparse, re, sys
from datetime import datetime
from pathlib import Path

HEX = r"0x([0-9a-fA-F]+)"
S_EXEC = re.compile(rf"\s*core\s+\d+:\s+{HEX}\s+\({HEX}\)\s+(.*)")             # Spike -l line: has the disassembly
S_COMMIT = re.compile(rf"\s*core\s+\d+:\s+\d+\s+{HEX}\s+\({HEX}\)(.*)")        # Spike commit line: has the effects
IBEX = re.compile(r"\s*\d+\s+\d+\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\s+(.*)")
REG = {"spike": re.compile(rf"\bx(\d+)\s+{HEX}"), "ibex": re.compile(rf"\bx(\d+)={HEX}")}
MEM = {"spike": re.compile(rf"\bmem\s+{HEX}(?:\s+{HEX})?"), "ibex": re.compile(rf"PA:{HEX}(?:\s+store:{HEX})?")}
FIELDS = ("pc", "insn", "reg", "mem")          # the first 4 entries of a record are what gets compared

def effects(kind, enc, rest):
    """-> ((reg, value) | None, (addr, store_data | None) | None)"""
    regs = [(int(n), int(v, 16)) for n, v in REG[kind].findall(rest) if int(n) != 0]   # x0 writes don't count
    mm, mem = MEM[kind].search(rest), None
    if mm:
        data = int(mm[2], 16) if mm[2] else None
        # only trust store data for 32-bit `sw`; sub-word formats differ between the tools
        is_sw = (enc & 3) == 3 and (enc & 0x7F) == 0x23 and ((enc >> 12) & 7) == 2
        mem = (int(mm[1], 16), data if is_sw else None)
    return (regs[-1] if regs else None), mem

def parse(path, kind):
    """-> list of (pc, encoding, reg, mem, disassembly, register/memory text, raw line)"""
    recs, last_exec = [], {}
    for line in open(path, errors="replace"):
        if kind == "spike":
            m = S_EXEC.match(line)
            if m:
                last_exec[int(m[1], 16)] = m[3].strip()
                continue
            m = S_COMMIT.match(line)
            if not m:
                continue
            pc, enc, info = int(m[1], 16), int(m[2], 16), m[3].strip()
            dis = last_exec.get(pc, "(no disassembly; run Spike with -l)")
        else:
            m = IBEX.match(line)
            if not m:
                continue
            pc, enc, rest = int(m[1], 16), int(m[2], 16), m[3]
            dis = re.split(r"\s+\S+[:=]0x", rest, maxsplit=1)[0].strip()
            info = rest[len(dis):].strip() if rest.startswith(dis) else rest
        reg, mem = effects(kind, enc, info if kind == "spike" else rest)
        recs.append((pc, enc, reg, mem, dis, info, line.strip()))
    return recs

def cut(recs, start_pc, halt_addr, name):
    """Drop everything before start_pc (Spike's boot ROM) and after the halt store."""
    i = next((k for k, r in enumerate(recs) if r[0] == start_pc), None)
    if i is None:
        sys.exit(f"ERROR: start PC {start_pc:#010x} not found in {name} log")
    recs = recs[i:]
    j = next((k for k, r in enumerate(recs) if r[3] and r[3][0] == halt_addr), None)
    return recs if j is None else recs[: j + 1]

def short(r):
    reg = f"x{r[2][0]}={r[2][1]:#010x}" if r[2] else "-"
    mem = "-" if not r[3] else f"@{r[3][0]:#010x}" + (f" data={r[3][1]:#010x}" if r[3][1] is not None else "")
    return f"reg write: {reg}   mem: {mem}"

def block(i, s, b):
    diff = ", ".join(n for n, x, y in zip(FIELDS, s[:4], b[:4]) if x != y)
    return [f"#{i}  PC {s[0]:#010x}   differs in: {diff}",
            f"  spike: insn {s[1]:#010x}   {s[4]}", f"         {short(s)}", f"         registers/memory: {s[5] or '-'}",
            f"  ibex : insn {b[1]:#010x}   {b[4]}", f"         {short(b)}", f"         registers/memory: {b[5] or '-'}", ""]

def main():
    root = Path(__file__).resolve().parent.parent
    report = root / "out/compare.log"                   # hardcoded, written on every run
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spike", type=Path, default=root / "out/spike_commits.log")
    ap.add_argument("--ibex", type=Path, default=root / "out/trace_core_00000000.log")
    ap.add_argument("--report", type=Path, default=report, help="where to write the full report (default out/compare.log)")
    ap.add_argument("--start-pc", type=lambda v: int(v, 16), default=0x00100080,
                    help="hex PC where both runs are aligned (default: reset vector 100080)")
    ap.add_argument("--halt-addr", type=lambda v: int(v, 16), default=0x20008,
                    help="hex address of the halt store that ends the run (default 20008)")
    ap.add_argument("--context", type=int, default=3, help="instructions shown before the first mismatch")
    a = ap.parse_args()

    sp = cut(parse(a.spike, "spike"), a.start_pc, a.halt_addr, "Spike")
    ib = cut(parse(a.ibex, "ibex"), a.start_pc, a.halt_addr, "Ibex")
    bad = [(i, s, b) for i, (s, b) in enumerate(zip(sp, ib)) if s[:4] != b[:4]]
    n = min(len(sp), len(ib))
    early = len(sp) != len(ib)
    wrong = len(bad) + abs(len(sp) - len(ib))
    verdict = "MATCH" if not bad and not early else "MISMATCH"

    head = [f"Spike vs Ibex comparison   {datetime.now():%Y-%m-%d %H:%M:%S}",
            f"spike log: {a.spike}", f"ibex log : {a.ibex}",
            f"range    : {a.start_pc:#010x} .. halt store at {a.halt_addr:#x}",
            f"Spike {len(sp)} instructions, Ibex {len(ib)} instructions",
            f"Same instructions : {n - len(bad)}", f"Wrong instructions: {wrong}", f"RESULT: {verdict}", ""]
    pre, blocks, post = [], [block(i, s_, b_) for i, s_, b_ in bad], []
    if bad:
        i = bad[0][0]
        pre = ["Instructions just before the first mismatch (both agree):"]
        pre += [f"    {r[0]:#010x}  {r[4]}" for r in sp[max(0, i - a.context): i]]
        pre += ["", "MISMATCHED INSTRUCTIONS (after the first one, many are usually fallout):", ""]
    if early:
        longer, name = (sp, "Spike") if len(sp) > len(ib) else (ib, "Ibex")
        post = [f"RUN ENDED EARLY: {name} has {abs(len(sp) - len(ib))} more instruction(s). First few:"]
        post += [f"    {r[0]:#010x}  {r[4]}" for r in longer[n: n + 5]] + [""]
    flat = lambda bl: [ln for blk in bl for ln in blk]
    full = head + pre + flat(blocks) + post

    a.report.parent.mkdir(parents=True, exist_ok=True)
    a.report.write_text("\n".join(full) + "\n")           # written on EVERY run
    print("\n".join(head))                              # screen: summary only, details are in the log
    if bad:
        print(f"{len(bad)} mismatches (first at #{bad[0][0]}, PC {bad[0][1][0]:#010x})")
    if early:
        print("\n".join(post))
    print(f"full details in log: {a.report}")
    sys.exit(0 if verdict == "MATCH" else 1)

if __name__ == "__main__":
    main()