"""
ldst -- Redundant load/store elimination.   Owner: M5   Branch: opt/ldst   Stage: MIPS   order 10

Inside straight-line code keep a map  register -> variable label (e.g. {"$t0": "v_x"}).
 * lw $t5, v_x  while some $tK already holds v_x  -> drop it, rename later uses of $t5 to $tK
   (or replace by `move $t5, $tK`, the safer first version)
 * sw to v_x followed by another sw to v_x with no lw of v_x between -> drop the first
CHECKLIST
 [ ] clear the whole map at every label, branch, jump, jal, syscall
 [ ] a write to register $tK removes $tK from the map
 [ ] a `sw` to v_x refreshes the entry for v_x
 [ ] array accesses `v_a($t3)` never alias scalars v_x (different labels) -- but say so in the report
METRICS (suggest): lw_removed, sw_removed (static) + executed count via `Mars.jar nc ic`
"""
from .base import MIPSPass


class RedundantLoadStore(MIPSPass):
    flag = "ldst"
    description = "redundant load/store elimination"
    order = 10

    def run(self, lines):
        return lines  # TODO(M5)


PASS = RedundantLoadStore
