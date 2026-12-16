#!/usr/bin/env python3
"""Compare Spike commit logs and Ibex core trace logs."""

import argparse
import re
import signal
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, TextIO, Tuple


WFI_ENCODING = 0x10500073
DEFAULT_START_PCS: Tuple[int, ...] = (0x00100440, 0x00100444)


class TeeStream:
    """Mirror writes to stdout and an optional log file."""

    def __init__(self, primary: TextIO, secondary: Optional[TextIO]) -> None:
        self._primary = primary
        self._secondary = secondary

    def write(self, data: str) -> int:
        written = self._primary.write(data)
        if self._secondary is not None:
            self._secondary.write(data)
        return written

    def flush(self) -> None:
        self._primary.flush()
        if self._secondary is not None:
            self._secondary.flush()


@dataclass
class InsnRecord:
    pc: int
    encoding: int
    disasm: str = ""
    reg_write: Optional[Tuple[str, int]] = None  # ("x17", 0x...)
    raw_line: str = ""


def norm_hex(val: int, width: int = 8) -> str:
    return f"0x{val:0{width}x}"


def parse_spike_log(path: Path) -> List[InsnRecord]:
    """
    Parse Spike log lines:
      Exec:   core   0: 0x00001000 (0x00000297) auipc   t0, 0x0
      Commit: core   0: 3 0x00001000 (0x00000297) x5  0x00001000 mem 0x00001018
    """
    records: List[InsnRecord] = []
    pending_exec: Optional[Tuple[int, int, str]] = None

    exec_re = re.compile(
        r"^\s*core\s+\d+:\s+(0x[0-9a-fA-F]+)\s+\((0x[0-9a-fA-F]+)\)\s+(.*)$"
    )
    commit_re = re.compile(
        r"^\s*core\s+\d+:\s+\d+\s+(0x[0-9a-fA-F]+)\s+\((0x[0-9a-fA-F]+)\)(.*)$"
    )
    reg_write_re = re.compile(r"\b(x\d+)\s+(0x[0-9a-fA-F]+)\b")

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw_line in f:
            line = raw_line.rstrip("\r\n")
            if not line.strip() or not line.lstrip().startswith("core") or ">>>>" in line:
                continue

            m_commit = commit_re.match(line)
            if m_commit:
                c_pc = int(m_commit.group(1), 16)
                c_enc = int(m_commit.group(2), 16)
                tail = m_commit.group(3)

                reg_write: Optional[Tuple[str, int]] = None
                m_reg = reg_write_re.search(tail)
                if m_reg and m_reg.group(1) != "x0":
                    reg_write = (m_reg.group(1), int(m_reg.group(2), 16))

                disasm = ""
                if pending_exec is not None:
                    p_pc, _, p_disasm = pending_exec
                    if p_pc == c_pc:
                        disasm = p_disasm
                    pending_exec = None

                records.append(
                    InsnRecord(
                        pc=c_pc,
                        encoding=c_enc,
                        disasm=disasm,
                        reg_write=reg_write,
                        raw_line=line,
                    )
                )
                continue

            m_exec = exec_re.match(line)
            if m_exec:
                if pending_exec is not None:
                    p_pc, p_enc, p_disasm = pending_exec
                    records.append(
                        InsnRecord(
                            pc=p_pc,
                            encoding=p_enc,
                            disasm=p_disasm,
                            reg_write=None,
                            raw_line=line,
                        )
                    )
                pending_exec = (
                    int(m_exec.group(1), 16),
                    int(m_exec.group(2), 16),
                    m_exec.group(3).strip(),
                )

    if pending_exec is not None:
        p_pc, p_enc, p_disasm = pending_exec
        records.append(
            InsnRecord(pc=p_pc, encoding=p_enc, disasm=p_disasm, reg_write=None)
        )

    return records


def parse_ibex_trace(path: Path) -> List[InsnRecord]:
    """
    Parse Ibex trace lines:
      Time    Cycle   PC      Insn    Decoded instruction     Register and memory contents
      24      8       00100670 00000093 addi x1,x0,0          x0:0x00000000  x1=0x00000000
    """
    records: List[InsnRecord] = []
    line_re = re.compile(
        r"^\s*\d+\s+\d+\s+([0-9a-fA-F]{1,8})\s+([0-9a-fA-F]{4,8})\s+(.*)$"
    )
    reg_eq_re = re.compile(r"\b(x\d+)=(?:0x)?([0-9a-fA-F]+)\b")

    with path.open("r", encoding="utf-8", errors="replace") as f:
        for raw_line in f:
            line = raw_line.rstrip("\r\n")
            if not line.strip():
                continue

            m = line_re.match(line)
            if not m:
                continue

            pc_val = int(m.group(1), 16)
            enc_val = int(m.group(2), 16)
            rest = m.group(3)

            reg_write: Optional[Tuple[str, int]] = None
            reg_writes = [(r, v) for (r, v) in reg_eq_re.findall(rest) if r != "x0"]
            if reg_writes:
                last_reg, last_val = reg_writes[-1]
                reg_write = (last_reg, int(last_val, 16))

            records.append(
                InsnRecord(
                    pc=pc_val,
                    encoding=enc_val,
                    disasm=rest.strip(),
                    reg_write=reg_write,
                    raw_line=line,
                )
            )

    return records


def find_start_index(recs: List[InsnRecord], candidate_pcs: Sequence[int]) -> Optional[int]:
    """Return the index of the first record matching any PC in candidate_pcs."""
    for target_pc in candidate_pcs:
        idx = next((i for i, r in enumerate(recs) if r.pc == target_pc), None)
        if idx is not None:
            return idx
    return None


def slice_from_start_pc(
    spike_recs: List[InsnRecord],
    ibex_recs: List[InsnRecord],
    candidate_pcs: Sequence[int] = DEFAULT_START_PCS,
    skip_wfi: bool = True,
) -> Tuple[List[InsnRecord], List[InsnRecord], Optional[int]]:
    """
    Slice both streams starting AT the first matching start PC (0x00100440 or 0x00100444).
    Optionally strips trailing wfi instructions.
    """
    spike_idx = find_start_index(spike_recs, candidate_pcs)
    ibex_idx = find_start_index(ibex_recs, candidate_pcs)

    start_pc: Optional[int] = None
    if spike_idx is not None and ibex_idx is not None:
        start_pc = spike_recs[spike_idx].pc
        spike_sliced = spike_recs[spike_idx:]
        ibex_sliced = ibex_recs[ibex_idx:]
    elif spike_idx is not None:
        start_pc = spike_recs[spike_idx].pc
        spike_sliced = spike_recs[spike_idx:]
        ibex_sliced = ibex_recs
    elif ibex_idx is not None:
        start_pc = ibex_recs[ibex_idx].pc
        spike_sliced = spike_recs
        ibex_sliced = ibex_recs[ibex_idx:]
    else:
        spike_sliced = spike_recs
        ibex_sliced = ibex_recs

    if skip_wfi:
        while spike_sliced and spike_sliced[-1].encoding == WFI_ENCODING:
            spike_sliced.pop()
        while ibex_sliced and ibex_sliced[-1].encoding == WFI_ENCODING:
            ibex_sliced.pop()

    return spike_sliced, ibex_sliced, start_pc


def compare_streams(
    spike_recs: List[InsnRecord],
    ibex_recs: List[InsnRecord],
    verbose: bool = False,
) -> Tuple[int, int, List[str], List[Dict[str, str]]]:
    total = min(len(spike_recs), len(ibex_recs))
    same_count = 0
    mismatch_pcs: List[str] = []
    details: List[Dict[str, str]] = []

    for i in range(total):
        s = spike_recs[i]
        b = ibex_recs[i]

        pc_ok = s.pc == b.pc
        enc_ok = s.encoding == b.encoding
        reg_ok = s.reg_write == b.reg_write

        if pc_ok and enc_ok and reg_ok:
            same_count += 1
        else:
            pc_str = norm_hex(b.pc if b.pc else s.pc)
            mismatch_pcs.append(pc_str)
            s_reg = f"{s.reg_write[0]}={norm_hex(s.reg_write[1])}" if s.reg_write else "None"
            b_reg = f"{b.reg_write[0]}={norm_hex(b.reg_write[1])}" if b.reg_write else "None"
            details.append(
                {
                    "index": str(i),
                    "pc": pc_str,
                    "spike_pc": norm_hex(s.pc),
                    "ibex_pc": norm_hex(b.pc),
                    "spike_enc": norm_hex(s.encoding),
                    "ibex_enc": norm_hex(b.encoding),
                    "spike_reg": s_reg,
                    "ibex_reg": b_reg,
                    "ibex_line": b.raw_line,
                }
            )
            if verbose:
                print(
                    f"[MISMATCH #{len(details)}] idx={i} "
                    f"PC: spike={norm_hex(s.pc)} ibex={norm_hex(b.pc)} | "
                    f"ENC: spike={norm_hex(s.encoding)} ibex={norm_hex(b.encoding)} | "
                    f"REG: spike={s_reg} ibex={b_reg}"
                )

    wrong_count = len(mismatch_pcs) + abs(len(spike_recs) - len(ibex_recs))
    return same_count, wrong_count, mismatch_pcs, details


def print_ibex_lines_for_pcs(
    ibex_recs: List[InsnRecord],
    mismatch_pcs: List[str],
    unique_only: bool = True,
) -> None:
    if not mismatch_pcs:
        return

    target_ints = {int(pc, 16) for pc in mismatch_pcs}
    lines_by_pc: Dict[int, List[str]] = {pc_int: [] for pc_int in target_ints}
    seen_lines: set[str] = set()

    for rec in ibex_recs:
        if rec.pc in target_ints and rec.raw_line:
            if unique_only and rec.raw_line in seen_lines:
                continue
            seen_lines.add(rec.raw_line)
            lines_by_pc[rec.pc].append(rec.raw_line)

    print("\nIbex trace lines for mismatched PCs:")
    ordered_pcs = list(dict.fromkeys(mismatch_pcs)) if unique_only else mismatch_pcs
    for pc_str in ordered_pcs:
        pc_int = int(pc_str, 16)
        print(f"  PC {pc_str}:")
        matched_lines = lines_by_pc.get(pc_int, [])
        if matched_lines:
            for ln in matched_lines:
                print(f"    {ln}")
        else:
            print("    (no matching Ibex line found)")


def parse_hex_pc(val: str) -> int:
    return int(val.strip(), 16)


def main() -> None:
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)

    script_dir = Path(__file__).resolve().parent
    default_out = script_dir.parent / "out"

    parser = argparse.ArgumentParser(
        description="Compare Spike commit logs and Ibex trace logs."
    )
    parser.add_argument(
        "--spike",
        type=Path,
        default=default_out / "spike_commits.log",
        help="Path to spike_commits.log (default: ../out/spike_commits.log)",
    )
    parser.add_argument(
        "--ibex",
        type=Path,
        default=default_out / "trace_core_00000000.log",
        help="Path to trace_core_00000000.log (default: ../out/trace_core_00000000.log)",
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        default=default_out / "ibex_vs_spike.log",
        help="Path to save comparison report .log (default: ../out/ibex_vs_spike.log)",
    )
    parser.add_argument(
        "--start-pc",
        nargs="+",
        type=parse_hex_pc,
        default=list(DEFAULT_START_PCS),
        help="Candidate start PCs in hex, tried in order (default: 0x00100440 0x00100444)",
    )
    parser.add_argument(
        "--no-log-file",
        action="store_true",
        help="Disable writing output to --log-file",
    )
    parser.add_argument(
        "--no-skip-wfi",
        action="store_true",
        help="Do not strip trailing wfi instructions",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print per-instruction mismatch details",
    )
    parser.add_argument(
        "--all-occurrences",
        action="store_true",
        help="Print every occurrence of mismatched PCs instead of deduplicating",
    )
    args = parser.parse_args()

    log_fp: Optional[TextIO] = None
    orig_stdout = sys.stdout
    try:
        if not args.no_log_file:
            args.log_file.parent.mkdir(parents=True, exist_ok=True)
            log_fp = args.log_file.open("w", encoding="utf-8")
            sys.stdout = TeeStream(orig_stdout, log_fp)

        spike_all = parse_spike_log(args.spike)
        ibex_all = parse_ibex_trace(args.ibex)

        candidate_labels = ", ".join(norm_hex(p) for p in args.start_pc)
        spike_cmp, ibex_cmp, start_pc = slice_from_start_pc(
            spike_all,
            ibex_all,
            candidate_pcs=args.start_pc,
            skip_wfi=not args.no_skip_wfi,
        )

        if start_pc is not None:
            print(f"Starting comparison at PC {norm_hex(start_pc)}")
        else:
            print(
                f"Warning: start PC ({candidate_labels}) not found; comparing from start of logs."
            )

        if len(spike_cmp) != len(ibex_cmp):
            print(
                f"Note: instruction counts differ after trimming "
                f"(Spike={len(spike_cmp)}, Ibex={len(ibex_cmp)})."
            )

        same_count, wrong_count, mismatch_pcs, _ = compare_streams(
            spike_cmp, ibex_cmp, verbose=args.verbose
        )

        print(f"\nSame instructions:  {same_count}")
        print(f"Wrong instructions: {wrong_count}")
        print("Mismatched PCs:")
        if mismatch_pcs:
            for pc in mismatch_pcs:
                print(f"  {pc}")
            print_ibex_lines_for_pcs(
                ibex_cmp, mismatch_pcs, unique_only=not args.all_occurrences
            )
        else:
            print("  None")

        if log_fp is not None:
            print(f"\nSaved report to: {args.log_file}")
    finally:
        sys.stdout = orig_stdout
        if log_fp is not None:
            log_fp.close()


if __name__ == "__main__":
    main()