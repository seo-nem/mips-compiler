"""
Plug-in interface for ALL optimizations.

To add a pass you create ONE file  optimizations/<flag>.py  that ends with
        PASS = YourClass
Nothing else is edited anywhere (no registry, no compiler.py change), so five
people can work in parallel with zero merge conflicts.

Three stages:
  ASTPass      run(program) -> program        reads/rewrites the AST (before codegen)
  CodegenPass  configure(opts)                flips switches in CodegenOptions (isel, ...)
  MIPSPass     run(lines)   -> lines          rewrites list[MipsLine] (after codegen)

Every pass has  self.stats  (a Counter).  Call self.bump("folded_exprs") whenever the
pass does something -- these are your "what the pass did" metric.  The pipeline adds
instr_before / instr_after automatically for MIPS passes.  `compiler.py --stats` prints them.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    from mipsc.ast_nodes import Program
    from mipsc.codegen import CodegenOptions
    from mipsc.mips_ir import MipsLine


class OptimizationPass(ABC):
    flag: str = ""            # CLI name, e.g. "cf"   (--opt cf)
    description: str = ""
    stage: str = ""           # 'ast' | 'codegen' | 'mips'
    order: int = 100          # lower runs first inside its stage
    internal: bool = False    # True = excluded from `--opt all` and from run_tests

    def __init__(self):
        self.stats: Counter = Counter()

    def bump(self, key: str, n: int = 1):
        self.stats[key] += n


class ASTPass(OptimizationPass):
    stage = "ast"

    @abstractmethod
    def run(self, program: "Program") -> "Program":
        """Return an equivalent program.  Must preserve what print() outputs."""


class CodegenPass(OptimizationPass):
    stage = "codegen"

    @abstractmethod
    def configure(self, opts: "CodegenOptions") -> None:
        """Flip switches before code generation."""


class MIPSPass(OptimizationPass):
    stage = "mips"

    @abstractmethod
    def run(self, lines: List["MipsLine"]) -> List["MipsLine"]:
        """Return equivalent instructions.  Never delete a label that something jumps to."""
