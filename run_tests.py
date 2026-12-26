#!/usr/bin/env python3
"""
run_tests.py -- correctness + benchmark runner.

For every tests/samples/sample*.txt it compiles:  baseline (--opt none), every optimization
alone, and `all`; runs each .asm in MARS; checks the printed output is IDENTICAL to the
baseline; and reports
   * static instruction count   (the shared group metric, .text instruction lines only)
   * executed instruction count (Mars.jar `ic`)
   * reduction % vs baseline
Files are written with the submission naming:  build/sampleN_output.asm, build/sampleN_output_<flag>.asm
Results:  build/results.csv  and  build/results.md  (paste the md table into the report).
Also checks tests/samples/err_*.txt: compile must FAIL and the message must contain a line number.

Usage
  python run_tests.py --mars path/to/Mars.jar
  python run_tests.py --no-mars                  # static counts only (no Java needed)
  python run_tests.py --flags cf,dce --sample sample3
MARS jar location: --mars, or env MARS_JAR, or ./Mars.jar.
"""
import argparse
import csv
import difflib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from mipsc.mips_ir import count_instructions_text  # noqa: E402
from optimizations import discover  # noqa: E402

# MARS nc ic prints the count as the last non-empty line (often just an integer).
IC_RE = re.compile(r"\s*(?:instruction count\s*:\s*)?(\d+)\s*", re.I)
MARS_ERR_RE = re.compile(r"^\s*(?:Error\b|Exception terminated\b|Processing terminated due to errors\b)", re.M | re.I)


def compile_to(src: Path, out: Path, flag: str):
    cmd = [sys.executable, str(ROOT / "compiler.py"), str(src), "-o", str(out), "--opt", flag, "--stats"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    # Record each pass's own counters as well as the shared instruction counts.
    stats = {}
    if p.returncode == 0 and p.stderr.strip():
        try:
            stats = json.loads(p.stderr)
        except json.JSONDecodeError:
            pass
    return p.returncode, p.stderr.strip(), stats


def run_mars(jar: str, asm: Path, timeout: int):
    """-> (ok, program_output, executed_instruction_count_or_None)"""
    try:
        p = subprocess.run(["java", "-jar", jar, "nc", "ic", "ae1", "se1", str(asm)],
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "TIMEOUT (infinite loop?)", None
    except FileNotFoundError:
        sys.exit("java not found -- install a JRE or use --no-mars")
    blob = p.stdout + "\n" + p.stderr
    if p.returncode != 0 or MARS_ERR_RE.search(blob):
        return False, blob.strip(), None
    lines = p.stdout.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    match = IC_RE.fullmatch(lines.pop()) if lines else None
    if match is None:
        return False, "MARS did not return an instruction count:\n" + blob.strip(), None
    while lines and not lines[-1].strip():
        lines.pop()
    # Do not mistake a printed integer (e.g. 35) for the instruction count.
    return True, "\n".join(lines), int(match.group(1))


def pct(base, val):
    return round((base - val) / base * 100, 2) if base else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mars", default=os.environ.get("MARS_JAR", str(ROOT / "Mars.jar")))
    ap.add_argument("--samples", default=str(ROOT / "tests" / "samples"))
    ap.add_argument("--out", default=str(ROOT / "build"))
    ap.add_argument("--flags", help="comma list (default: every non-internal pass found)")
    ap.add_argument("--sample", help="only this sample stem, e.g. sample3")
    ap.add_argument("--no-mars", action="store_true")
    ap.add_argument("--no-all", action="store_true", help="skip the combined `all` row")
    ap.add_argument("--timeout", type=int, default=20)
    a = ap.parse_args()
    if not a.no_mars and not Path(a.mars).is_file():
        ap.error(f"MARS jar not found: {a.mars}")

    registry = discover()
    flags = a.flags.split(",") if a.flags else sorted(f for f, c in registry.items() if not c.internal)
    configs = ["none"] + flags + ([] if a.no_all else ["all"])
    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    samples = sorted(Path(a.samples).glob("sample*.txt"))
    if a.sample:
        samples = [s for s in samples if s.stem == a.sample]
    if not samples:
        ap.error("No matching sample files found")

    rows, failed = [], False
    for src in samples:
        base_lines = base_out = base_ic = None
        for cfg in configs:
            asm = out_dir / (f"{src.stem}_output.asm" if cfg == "none" else f"{src.stem}_output_{cfg}.asm")
            rc, err, stats = compile_to(src, asm, cfg)
            row = dict(sample=src.stem, config=cfg, lines="", red_pct="", mars_ic="", ic_red_pct="", status="", pass_stats=json.dumps(stats, sort_keys=True))
            if rc != 0:
                row["status"] = "COMPILE_ERROR"
                print(f"[{src.stem}/{cfg}] {err}")
                rows.append(row)
                failed = True
                if cfg == "none":
                    break
                continue
            lines = count_instructions_text(asm.read_text())
            row["lines"] = lines
            ok, output, ic = (True, None, None) if a.no_mars else run_mars(a.mars, asm, a.timeout)
            row["mars_ic"] = ic if ic is not None else ""
            if cfg == "none":
                base_lines, base_out, base_ic = lines, output, ic
                row["status"] = "BASELINE" if ok else "MARS_ERROR"
                if not ok:
                    print(f"[{src.stem}/none] MARS failed:\n{output}")
                    failed = True
                    rows.append(row)
                    break
            else:
                row["red_pct"] = pct(base_lines, lines)
                if ic is not None and base_ic:
                    row["ic_red_pct"] = pct(base_ic, ic)
                if a.no_mars:
                    row["status"] = "NOT_RUN"
                elif ok and output == base_out:
                    row["status"] = "PASS"
                else:
                    row["status"] = "FAIL"
                    failed = True
                    diff = "\n".join(list(difflib.unified_diff(
                        (base_out or "").splitlines(), (output or "").splitlines(),
                        "baseline", cfg, lineterm=""))[:20])
                    print(f"[{src.stem}/{cfg}] OUTPUT DIFFERS FROM BASELINE\n{diff}")
            rows.append(row)

    # error-case samples
    for src in sorted(Path(a.samples).glob("err_*.txt")):
        rc, err, _ = compile_to(src, out_dir / "err.asm", "none")
        good = rc == 1 and re.search(r":\d+:|line \d+", err)
        print(f"[{src.stem}] {'PASS' if good else 'FAIL'}  -> {err or '(no error reported)'}")
        failed |= not good

    cols = ["sample", "config", "lines", "red_pct", "mars_ic", "ic_red_pct", "status", "pass_stats"]
    with open(out_dir / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    md = ["| Sample | Config | Instr. in .asm | Reduction % | MARS executed | Exec. reduction % | Status | Pass counters |",
          "|---|---|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows]
    (out_dir / "results.md").write_text("\n".join(md) + "\n")

    print(f"\n{'sample':10} {'config':6} {'lines':>6} {'red%':>7} {'exec':>8} {'exec red%':>9}  status")
    for r in rows:
        print(f"{r['sample']:10} {r['config']:6} {str(r['lines']):>6} {str(r['red_pct']):>7} "
              f"{str(r['mars_ic']):>8} {str(r['ic_red_pct']):>9}  {r['status']}")
    print(f"\nwrote {out_dir/'results.csv'} and {out_dir/'results.md'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
