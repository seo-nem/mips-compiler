"""pipeline.py -- wires the stages together.  Nobody edits this after Dec 13 except M5 (bug fixes).

source -> Lexer -> Parser -> semantic check -> AST passes -> codegen (+codegen passes)
       -> MIPS passes -> asm text
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from optimizations import discover

from .ast_nodes import Program
from .codegen import CodeGenerator, CodegenOptions
from .errors import CompileError
from .lexer import Lexer
from .mips_ir import count_instructions, parse_asm, render
from .parser import Parser
from .semantic import check_semantics


@dataclass
class CompileResult:
    asm: str
    stats: Dict[str, Dict[str, int]] = field(default_factory=dict)
    program: Optional[Program] = None


def resolve_flags(opt_arg: str, registry) -> List[str]:
    """'none' | 'cf' | 'cf,dce' | 'all'  ->  ordered list of flags."""
    out: List[str] = []
    for name in (t.strip() for t in opt_arg.split(",") if t.strip()):
        if name == "none":
            continue
        if name == "all":
            out += [f for f, c in registry.items() if not c.internal]
        elif name in registry:
            out.append(name)
        else:
            raise CompileError(f"unknown optimization '{name}' (available: none, all, "
                               f"{', '.join(sorted(registry))})")
    return list(dict.fromkeys(out))


def compile_source(source: str, flags: Sequence[str] = ()) -> CompileResult:
    registry = discover()
    passes = sorted((registry[f]() for f in flags), key=lambda p: (p.order, p.flag))

    program = Parser(Lexer(source).tokenize()).parse_program()
    check_semantics(program)

    for p in (p for p in passes if p.stage == "ast"):
        program = p.run(program)

    opts = CodegenOptions()
    for p in (p for p in passes if p.stage == "codegen"):
        p.configure(opts)

    lines = parse_asm("\n".join(CodeGenerator(opts).generate(program)))

    for p in (p for p in passes if p.stage == "mips"):
        before = count_instructions(lines)
        lines = p.run(lines)
        p.stats["instr_before"] = before
        p.stats["instr_after"] = count_instructions(lines)

    return CompileResult(render(lines), {p.flag: dict(p.stats) for p in passes}, program)
