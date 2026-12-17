#!/usr/bin/env python3
# GTKWave translate filter: hex instruction word in, mnemonic out (uses spike-dasm).
import sys, subprocess, shutil
from pathlib import Path
tool = shutil.which("spike-dasm") or str(Path(__file__).resolve().parents[1] / "tools/bin/spike-dasm")
cache = {}
for line in sys.stdin:
    v = line.strip()
    if v not in cache:
        try:
            n = int(v, 16)
            r = subprocess.run([tool], input=f"DASM({n:#x})\n", capture_output=True, text=True)
            cache[v] = " ".join(r.stdout.split()) or v
        except Exception:
            cache[v] = v
    print(cache[v]); sys.stdout.flush()
