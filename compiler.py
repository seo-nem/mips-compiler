#!/usr/bin/env python3
"""CLI:  python compiler.py input.txt -o output.asm [--opt none|cf|cf,dce|all] [--stats] [--dump-ast]"""
import argparse
import json
import sys
from pathlib import Path

from mipsc.ast_nodes import dump
from mipsc.errors import CompileError
from mipsc.pipeline import compile_source, resolve_flags
from optimizations import discover


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Small integer language -> MIPS32 (MARS)")
    ap.add_argument("input", nargs="?", help="source file")
    ap.add_argument("-o", "--output", help="output .asm (default: <input>.asm)")
    ap.add_argument("--opt", default="none",
                    help="none (default) | one flag | comma list e.g. cf,dce | all")
    ap.add_argument("--stats", action="store_true", help="print per-pass counters as JSON on stderr")
    ap.add_argument("--dump-ast", action="store_true", help="print the AST (after AST passes) on stderr")
    ap.add_argument("--list-opts", action="store_true", help="list available optimization flags")
    args = ap.parse_args(argv)

    registry = discover()
    if args.list_opts:
        for flag, cls in sorted(registry.items()):
            print(f"{flag:6} [{cls.stage:7}] {cls.description}")
        return 0
    if not args.input:
        ap.error("input file required")

    src_path = Path(args.input)
    out_path = Path(args.output) if args.output else src_path.with_suffix(".asm")
    try:
        flags = resolve_flags(args.opt, registry)
        result = compile_source(src_path.read_text(), flags)
    except CompileError as e:
        where = f"{src_path}:{e.line}: " if e.line else ""
        print(f"{where}error: {e.message}", file=sys.stderr)
        return 1
    except NotImplementedError as e:
        print(f"not implemented yet: {e}", file=sys.stderr)
        return 2

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(result.asm)
    if args.dump_ast and result.program is not None:
        print(dump(result.program), file=sys.stderr)
    if args.stats:
        print(json.dumps(result.stats, indent=2), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
