"""
cf -- Constant folding.   Owner: M1        Branch: opt/cf      Stage: AST   order 10

DONE WHEN: every BinOp / Compare whose operands are both Const is replaced by a Const.
CHECKLIST
 [ ] subclass NodeTransformer; fold BOTTOM-UP (visit children first, then the node)
 [ ] use ast_nodes.wrap32() on + - * results (MIPS wraps at 32 bits; Python does not!)
 [ ] fold Compare of two Consts too (feeds uce later)   [ ] fold Ternary with a Const cond
 [ ] nested:  4*5+2  ->  22 in one run
 [ ] do NOT touch Var / ArrayAccess / Call
METRICS (suggest):  self.bump("folded_exprs")  +  instructions removed vs baseline (run_tests)
SAFETY ARGUMENT for the report: folding evaluates exactly what the CPU would evaluate.
"""
from .base import ASTPass


class ConstantFolding(ASTPass):
    flag = "cf"
    description = "constant folding"
    order = 10

    def run(self, program):
        return program  # TODO(M1)


PASS = ConstantFolding
