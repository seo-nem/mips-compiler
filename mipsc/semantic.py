"""
semantic.py -- Part 1, owner: M1 (after the lexer).

check_semantics(program) raises SemanticError(msg, line) for:
  * use of an undeclared variable / array / function
  * redeclaration in the same scope
  * array used without an index  (x = a;)   or scalar used with one  (x[1])
  * array size <= 0, wrong number of call arguments
  * a function calling another function (only 1 level: main -> f)
  * Compare used as a value / Ternary.cond not a Compare
It must NOT modify the AST.  Until implemented it accepts everything, so the
rest of the pipeline can already be tested.
"""
from __future__ import annotations

from .ast_nodes import Program


def check_semantics(program: Program) -> None:
    return None  # TODO(M1)
