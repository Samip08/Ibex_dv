#!/usr/bin/env python3
"""Run many random programs through Ibex and Spike in parallel. Every run gets its own folder.

  python3 scripts/run_batch.py --n 500 --workers 4
  python3 scripts/run_batch.py --n 100 --workers 8 -- --arith 70 --logic 30 --len 300
  BUG=1 python3 scripts/run_batch.py --n 200 --bugs 3
      restore the RTL, inject 3 bugs (default 1), build the buggy simulator, then run the batch on it

Everything after a bare `--` goes to Gen.py (not --seed / -o: the runner sets those).

Layout:  out/runs/<batch>/0000/  Test_source.S  Test.elf  trace_core_00000000.log  ibex_simple_system.log
                                 ibex_simple_system_pcount.csv  sim_stdout.log  spike_commits.log
                                 compare.log  result.json
         out/runs/<batch>/summary.csv   one line per run        batch_info.txt   how to reproduce the batch
Run 0000 goes first and alone: it rebuilds the shared objects in src/common and is a smoke test, so a broken
setup stops the batch after one run instead of after n.
"""
import argparse, concurrent.futures as cf, csv, json, os, random, shutil, signal, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "scripts/Gen.py"
RUN_SH = ROOT / "scripts/run.sh"
COMPARE = ROOT / "scripts/compare.py"
MAKEFILE = ROOT / "src/src/Makefile"
INJECT = ROOT / "scripts/inject_bug.py"
BUILD_BUG = ROOT / "scripts/build_bug.sh"
BUG_LOG = ROOT / "out/injected_bugs.log"
TEST_C = ROOT / "src/src/Test.c"                  # common.mk adds $(PROGRAM).c to every build, so it must exist
SPIKE_SH = ROOT / "deps/ibex/examples/simple_system/spike-simple-system.sh"
FLOW_OK = ("MATCH", "MISMATCH")                   # any other status means the flow itself broke


def tool_env():
    """Same two exports as scripts/env.sh, so the runner works even if env.sh was not sourced."""
    env = dict(os.environ)
    env["REPO"] = str(ROOT)
    env["PATH"] = f"{ROOT / 'tools/bin'}{os.pathsep}{env.get('PATH', '')}"
    env["SPIKE_PATH"] = str(ROOT / "tools/bin")
    return env


def run(cmd, cwd, env, timeout, out=subprocess.DEVNULL, err=subprocess.STDOUT):
    """Run cmd in its own process group. -> return code, or None if it timed out (whole group killed)."""
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
    try:
        return p.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        return None


def tail(path, n=300):
    try:
        return Path(path).read_text(errors="replace")[-n:].strip()
    except OSError:
        return ""


def clean_common(batch):
    """The shared objects in src/common (crt0.o ...) are not per-run: clear them so the next run rebuilds them with this --arch."""
    subprocess.run(["make", "-f", str(MAKEFILE), "clean"], cwd=batch, env=tool_env(), capture_output=True)


def probe(batch, a, gen_args, count=20):
    """Run up to count programs on the fresh buggy build. -> True at the first MISMATCH."""
    clean_common(batch)
    d = batch / "probe"
    for i in range(count):
        r = run_job(dict(id=f"p{i}", seed=random.randrange(2**32), dir=str(d), gen_args=gen_args, arch=a.arch,
                         t_build=a.build_timeout, t_sim=a.sim_timeout, t_spike=a.spike_timeout))
        shutil.rmtree(d)
        if r["status"] == "MISMATCH":
            return True
        if r["status"] in ("GEN_FAIL", "BUILD_FAIL", "SPIKE_FAIL", "COMPARE_ERROR"):
            sys.exit(f"ERROR: probe run failed with {r['status']}: {r['why']}")
    return False


def setup_bug(n, batch):
    """Restore the RTL, inject n bugs, build the buggy simulator. Any failure stops the batch. -> the new log text"""
    env = tool_env()

    def step(cmd):
        sys.stdout.flush()
        rc = subprocess.run(cmd, cwd=ROOT, env=env, stdin=subprocess.DEVNULL).returncode
        if rc:
            sys.exit(f"ERROR: {' '.join(cmd)} failed (exit {rc})")

    step([sys.executable, str(INJECT), "--restore"])
    start = BUG_LOG.stat().st_size if BUG_LOG.exists() else 0
    for _ in range(n):
        step([sys.executable, str(INJECT)])
    new = BUG_LOG.read_bytes()[start:] if BUG_LOG.exists() else b""
    (batch / "injected_bugs.log").write_bytes(new)
    step([str(BUILD_BUG)])
    return new.decode(errors="replace")


def run_job(j):
    """One program: generate, build, Ibex, Spike, compare. All files stay in j['dir']. -> result dict."""
    d, env, t0 = Path(j["dir"]), tool_env(), time.time()
    d.mkdir(parents=True)
    res = {"id": j["id"], "seed": j["seed"], "gen_args": j["gen_args"], "status": "", "why": "", "secs": {}}

    def done(status, why=""):
        res["status"], res["why"] = status, why
        res["secs"]["total"] = round(time.time() - t0, 3)
        (d / "result.json").write_text(json.dumps(res, indent=1) + "\n")
        return res

    def lap(name, t):
        res["secs"][name] = round(time.time() - t, 3)

    # 1. generate
    t = time.time()
    r = subprocess.run([sys.executable, str(GEN), "--seed", str(j["seed"]), "-o", str(d / "Test_source.S"), *j["gen_args"]],
                       capture_output=True, text=True, env=env)
    lap("gen", t)
    if r.returncode:
        return done("GEN_FAIL", r.stderr.strip()[-300:])

    # 2. build (make writes into the current folder, so each run builds in its own)
    t = time.time()
    (d / "Test.c").symlink_to(TEST_C)
    with open(d / "build.log", "w") as f:
        rc = run(["make", "-f", str(MAKEFILE), f"ARCH={j['arch']}", f"PROGRAM_CFLAGS=-I{TEST_C.parent}", "Test.elf"],
                 d, env, j["t_build"], f)
    for p in [*d.glob("*.o"), *d.glob("*.d")]:
        p.unlink()
    lap("build", t)
    if rc is None or rc != 0 or not (d / "Test.elf").exists():
        return done("BUILD_FAIL", "timeout" if rc is None else tail(d / "build.log"))
    (d / "build.log").unlink()

    # 3. Ibex (run.sh cd's into OUT_DIR, so the trace and logs land in this run's folder)
    t = time.time()
    with open(d / "sim_stdout.log", "w") as f:
        rc = run([str(RUN_SH), str(d / "Test.elf")], d, {**env, "OUT_DIR": str(d)}, j["t_sim"], f)
    lap("sim", t)
    hung = rc is None
    if hung and env.get("BUG") != "1":
        return done("SIM_TIMEOUT")
    traces = sorted(d.glob("trace_core_*.log"))
    if not traces or traces[0].stat().st_size == 0:
        return done("SIM_FAIL", tail(d / "sim_stdout.log"))
    res["sim_rc"] = rc

    # 4. Spike (its commit log is stderr)
    t = time.time()
    with open(d / "spike_commits.log", "w") as f:
        rc = run([str(SPIKE_SH), "-v", str(d / "Test.elf")], d, env, j["t_spike"], subprocess.DEVNULL, f)
    lap("spike", t)
    if rc is None:
        return done("SPIKE_TIMEOUT")
    if (d / "spike_commits.log").stat().st_size == 0:
        return done("SPIKE_FAIL")

    # 5. compare. Exit 0 = match, 1 = mismatch OR an ERROR exit, so the report text tells the two apart
    t = time.time()
    r = subprocess.run([sys.executable, str(COMPARE), "--spike", str(d / "spike_commits.log"), "--ibex", str(traces[0]),
                        "--report", str(d / "compare.log")], capture_output=True, text=True, env=env)
    lap("compare", t)
    if r.returncode == 0:
        return done("SIM_TIMEOUT" if hung else "MATCH")
    report = d / "compare.log"
    if report.exists() and "RESULT: MISMATCH" in report.read_text(errors="replace"):
        why = next((ln for ln in r.stdout.splitlines() if "mismatches (first at" in ln or "ENDED EARLY" in ln), "")
        return done("MISMATCH", f"sim timeout; {why}" if hung else why)
    return done("COMPARE_ERROR", (r.stderr or r.stdout).strip()[-300:])


def main():
    argv = sys.argv[1:]
    gen_args = []
    if "--" in argv:
        i = argv.index("--")
        argv, gen_args = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=100, help="number of programs (default 100)")
    ap.add_argument("--bugs", type=int, default=1, help="BUG=1 only: number of bugs to inject (default 1)")
    ap.add_argument("--tries", type=int, default=10, help="BUG=1 only: bugs to try before giving up on a visible one (default 10)")
    ap.add_argument("--workers", type=int, default=4, help="runs at the same time (default 4)")
    ap.add_argument("--batch-seed", type=int, default=None, help="seeds the per-run seeds, so a whole batch can be repeated")
    ap.add_argument("--arch", default=os.environ.get("ARCH", "rv32im_zicsr"), help="-march for the build (default rv32im_zicsr, like build.sh)")
    ap.add_argument("--out", type=Path, default=None, help="batch folder (default out/runs/<timestamp>)")
    ap.add_argument("--build-timeout", type=float, default=60, help="seconds (default 60)")
    ap.add_argument("--sim-timeout", type=float, default=60, help="seconds (default 60)")
    ap.add_argument("--spike-timeout", type=float, default=20, help="seconds (default 20)")
    ap.add_argument("--prune-pass", action="store_true", help="delete the folder of every MATCH run (summary.csv keeps the line)")
    a = ap.parse_args(argv)

    if a.n < 1 or a.workers < 1 or a.bugs < 1:
        sys.exit("ERROR: --n, --workers and --bugs must be at least 1")
    if any(x in ("--seed", "-o", "--out") or x.startswith(("--seed=", "--out=")) for x in gen_args):
        sys.exit("ERROR: --seed and -o/--out are set by the runner; pass the other Gen.py knobs after --")
    bug = os.environ.get("BUG") == "1"
    for p in (GEN, RUN_SH, COMPARE, MAKEFILE, TEST_C, SPIKE_SH, *((INJECT, BUILD_BUG) if bug else ())):
        if not p.exists():
            sys.exit(f"ERROR: missing {p}")

    batch = (a.out or ROOT / "out/runs" / datetime.now().strftime("%Y%m%d_%H%M%S")).resolve()
    try:
        batch.mkdir(parents=True)
    except FileExistsError:
        sys.exit(f"ERROR: {batch} already exists")
    if a.batch_seed is None:
        a.batch_seed = random.randrange(2**32)
    rng = random.Random(a.batch_seed)
    seeds = [rng.randrange(2**32) for _ in range(a.n)]
    (batch / "batch_info.txt").write_text(
        f"started    {datetime.now():%Y-%m-%d %H:%M:%S}\ncommand    {' '.join(sys.argv)}\n"
        f"n {a.n}   workers {a.workers}   batch-seed {a.batch_seed}   arch {a.arch}   BUG={os.environ.get('BUG', '')}\n"
        f"gen args   {' '.join(gen_args)}\nrepeat     python3 scripts/run_batch.py --n {a.n} --batch-seed {a.batch_seed}"
        f"{' -- ' + ' '.join(gen_args) if gen_args else ''}\n")

    if bug:
        for attempt in range(1, a.tries + 1):
            entry = setup_bug(a.bugs, batch)
            print(f"checking that the tests can see the bug (try {attempt}/{a.tries}) ...", flush=True)
            if probe(batch, a, gen_args):
                print("bug is visible, starting the batch")
                break
            print("20 programs all matched: discarding this bug (saved in missed_bugs.log)")
            with open(batch / "missed_bugs.log", "a") as f:
                f.write(entry)
        else:
            sys.exit(f"ERROR: no visible bug in {a.tries} tries, see {batch / 'missed_bugs.log'}")

    clean_common(batch)

    jobs = [dict(id=f"{i:04d}", seed=s, dir=str(batch / f"{i:04d}"), gen_args=gen_args, arch=a.arch,
                 t_build=a.build_timeout, t_sim=a.sim_timeout, t_spike=a.spike_timeout) for i, s in enumerate(seeds)]
    results, t_start, step = [], time.time(), max(1, a.n // 50)

    def collect(r):
        results.append(r)
        if r["status"] != "MATCH" or len(results) % step == 0 or len(results) == a.n:
            print(f"[{len(results)}/{a.n}] {r['id']}  {r['status']:<13} {r['secs'].get('total', 0):5.2f}s  seed {r['seed']}  {r['why'][:80]}", flush=True)
        if a.prune_pass and r["status"] == "MATCH":
            shutil.rmtree(batch / r["id"])

    first = run_job(jobs[0])                          # alone and first: builds the shared objects, doubles as a smoke test
    collect(first)
    bug_hang = os.environ.get("BUG") == "1" and first["status"] == "SIM_TIMEOUT"
    if first["status"] not in FLOW_OK and not bug_hang:
        print(f"\nRun 0000 failed with {first['status']}, so the setup is broken, not the programs. Stopping.")
        print(f"look in {batch / '0000'}  (build.log / sim_stdout.log / result.json)")
        sys.exit(2)
    if a.n > 1:
        ex = cf.ProcessPoolExecutor(max_workers=a.workers)
        try:
            for fut in cf.as_completed([ex.submit(run_job, j) for j in jobs[1:]]):
                collect(fut.result())
        except KeyboardInterrupt:
            ex.shutdown(wait=False, cancel_futures=True)
            print("\ninterrupted: runs already started will still finish on their own")
            sys.exit(130)
        ex.shutdown()

    wall = time.time() - t_start
    results.sort(key=lambda r: r["id"])
    with open(batch / "summary.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "seed", "status", "secs", "why"])
        w.writerows([r["id"], r["seed"], r["status"], r["secs"].get("total", ""), r["why"]] for r in results)
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    bad = [r for r in results if r["status"] != "MATCH"]
    print(f"\nbatch   : {batch}")
    print(f"programs: {len(results)}   workers: {a.workers}   wall: {wall:.1f}s   ({len(results) / wall:.2f} programs/s)")
    print("status  : " + "   ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    if bad:
        print("details  : <batch>/<id>/compare.log (mismatch) or result.json (anything else)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
