"""
uce -- Unreachable code elimination (bonus).   Owner: M2     Stage: AST   order 20

Removes code that can never run:
 1. the dead branch of an 'if' whose condition compares two constant expressions
 2. a 'while' whose condition is always false, and the body/step of such a 'for'
 3. statements that follow a 'return' (or an 'if' that returns on both branches)

Declarations inside removed code are kept (without an init), because the code
generator still needs storage for names that are used elsewhere.
"""
import operator

from mipsc.ast_nodes import (ArrayDecl, BinOp, Const, For, If, Return, VarDecl, While,
                             iter_child_nodes, wrap32)

from .base import ASTPass

ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul, "<<": operator.lshift}
RELOPS = {"<": operator.lt, ">": operator.gt, "<=": operator.le,
          ">=": operator.ge, "==": operator.eq, "!=": operator.ne}


def constant(expr):
    """Value of an expression built only from constants, otherwise None."""
    if isinstance(expr, Const):
        return wrap32(expr.value)
    if isinstance(expr, BinOp):
        left, right = constant(expr.left), constant(expr.right)
        if left is not None and right is not None:
            return wrap32(ARITH[expr.op](left, right))
    return None


def truth(cond):
    """True / False if the condition is known at compile time, otherwise None."""
    left, right = constant(cond.left), constant(cond.right)
    if left is None or right is None:
        return None
    return RELOPS[cond.op](left, right)


def declarations(node):
    """Every declaration inside node, with no initial value."""
    if isinstance(node, VarDecl):
        return [VarDecl(node.name, line=node.line)]
    if isinstance(node, ArrayDecl):
        return [node]
    found = []
    for child in iter_child_nodes(node):
        found += declarations(child)
    return found


class UnreachableCodeElimination(ASTPass):
    flag = "uce"
    description = "remove code that can never run"
    order = 20

    def run(self, program):
        for func in program.functions:
            self.clean(func.body)
        self.clean(program.body)
        return program

    def clean(self, block):
        """Rewrite a statement list in place.  Returns True if it always returns."""
        kept = []
        returns = False
        for stmt in block:
            if returns:
                kept += self.discard([stmt])
                continue
            if isinstance(stmt, Return):
                kept.append(stmt)
                returns = True
            elif isinstance(stmt, If):
                value = truth(stmt.cond)
                if value is None:
                    then_returns = self.clean(stmt.then_body)
                    else_returns = self.clean(stmt.else_body)
                    kept.append(stmt)
                    returns = then_returns and else_returns
                else:
                    taken, dead = stmt.then_body, stmt.else_body
                    if not value:
                        taken, dead = dead, taken
                    self.bump("constant_conditions")
                    kept += self.discard(dead)
                    returns = self.clean(taken)
                    kept += taken
            elif isinstance(stmt, While) and truth(stmt.cond) is False:
                self.bump("constant_conditions")
                kept += self.discard([stmt])
            elif isinstance(stmt, For) and stmt.cond is not None and truth(stmt.cond) is False:
                # the init still runs once; body and step never do
                self.bump("constant_conditions")
                if stmt.init is not None:
                    kept.append(stmt.init)
                kept += self.discard(stmt.body + ([stmt.step] if stmt.step else []))
            else:
                if isinstance(stmt, (While, For)):
                    self.clean(stmt.body)  # may run zero times: never "returns"
                kept.append(stmt)
        block[:] = kept
        return returns

    def discard(self, statements):
        """Count the removed statements and give back only their declarations."""
        kept = []
        for stmt in statements:
            if isinstance(stmt, ArrayDecl) or (isinstance(stmt, VarDecl) and stmt.init is None):
                kept.append(stmt)  # nothing to run, so nothing is removed
                continue
            self.bump("unreachable_statements_removed")
            kept += declarations(stmt)
        return kept


PASS = UnreachableCodeElimination
