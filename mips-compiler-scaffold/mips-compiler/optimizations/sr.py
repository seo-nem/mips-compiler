"""
sr -- Strength reduction.   Owner: M3     Branch: opt/sr     Stage: AST   order 20

Plan: rewrite BinOp('*', x, Const(2**k)) (either operand order) into BinOp('<<', x, Const(k)).
Codegen already emits `sll rd, rs, k` for '<<'.   *2 may become x + x if you prefer.
CHECKLIST
 [ ] k >= 1 only (skip *1 and *0 -- that is algebraic simplification, not yours)
 [ ] skip negative constants, skip non-powers of two (or decide + justify in the report)
 [ ] left shift of a signed 32-bit value wraps exactly like mul -- write that safety argument
 [ ] report a case where it does NOT help (baseline `li` + `mul` -> `sll` saves 1 instruction
     only because the li disappears: show the numbers)
METRICS (suggest): mults_replaced, instructions removed
"""
from .base import ASTPass


class StrengthReduction(ASTPass):
    flag = "sr"
    description = "strength reduction (mul by 2^k -> shift)"
    order = 20

    def run(self, program):
        return program  # TODO(M3)


PASS = StrengthReduction
