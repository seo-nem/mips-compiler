"""
peep -- Peephole optimization.   Owner: M4     Branch: opt/peep    Stage: MIPS   order 20

Slide a 2-3 instruction window over `lines` (list[MipsLine], see mipsc/mips_ir.py).
Patterns from the spec: `sw r,X ; lw r,X` -> drop the lw      `move r,r` -> drop
                        `j L ; L:` -> drop the j
CHECKLIST
 [ ] sw $t0, X / lw $t1, X  (DIFFERENT register) -> replace the lw by `move $t1, $t0`
 [ ] never match across a label (a jump may land between the two instructions)
 [ ] repeat until no change (one pattern can expose another)
 [ ] count each pattern type separately: self.bump("redundant_lw"), self.bump("self_move"), ...
"""
from .base import MIPSPass


class Peephole(MIPSPass):
    flag = "peep"
    description = "peephole optimization"
    order = 20

    def run(self, lines):
        return lines  # TODO(M4)


PASS = Peephole
