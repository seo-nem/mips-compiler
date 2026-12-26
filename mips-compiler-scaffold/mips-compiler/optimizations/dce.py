"""
dce -- Dead code elimination (limited).   Owner: M2     Branch: opt/dce    Stage: AST   order 30

Two required cases ONLY:
 1. variable assigned but NEVER read anywhere -> drop its assignments
    (keep the statement if the RHS contains a Call)
 2. an assignment overwritten later in the SAME straight-line run with no read in between
CHECKLIST
 [ ] "read" = appears in an expression, condition, array index, print, return
 [ ] straight-line = stop at If / While / For / Call boundaries; never reason across them
 [ ] VarDecl with an init counts as an assignment (drop the init, keep the declaration!)
 [ ] array element stores: do NOT remove unless you can justify it in the report
METRICS (suggest): dead_assignments_removed, lines removed
"""
from .base import ASTPass


class DeadCodeElimination(ASTPass):
    flag = "dce"
    description = "dead code elimination (limited)"
    order = 30

    def run(self, program):
        return program  # TODO(M2)


PASS = DeadCodeElimination
