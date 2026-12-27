"""
dce -- Dead code elimination (limited).   Owner: M2     Branch: opt/dce    Stage: AST   order 30

Case 1: a scalar that is never read anywhere -> drop its assignments.
Case 2: an assignment overwritten later in the same straight-line run, with no
        read in between.
Statements whose right side calls a function are always kept.
A VarDecl keeps its declaration; only the init is dropped.
Array element stores are never removed.
"""
from mipsc.ast_nodes import (ArrayAccess, Assign, Call, For, If, Return, Var, VarDecl,
                             While, iter_child_nodes)

from .base import ASTPass


def walk(node):
    yield node
    for child in iter_child_nodes(node):
        yield from walk(child)


def reads_of(node):
    """Names of the scalars read inside node.  An assignment target is a write."""
    if isinstance(node, Var):
        return {node.name}
    if isinstance(node, Assign):
        names = reads_of(node.value)
        if isinstance(node.target, ArrayAccess):
            names |= reads_of(node.target.index)
        return names
    names = set()
    for child in iter_child_nodes(node):
        names |= reads_of(child)
    return names


def has_call(node):
    return any(isinstance(n, Call) for n in walk(node))


def written_scalar(stmt):
    """(name, value) if stmt stores into a scalar, else (None, None)."""
    if isinstance(stmt, Assign) and isinstance(stmt.target, Var):
        return stmt.target.name, stmt.value
    if isinstance(stmt, VarDecl) and stmt.init is not None:
        return stmt.name, stmt.init
    return None, None


class DeadCodeElimination(ASTPass):
    flag = "dce"
    description = "remove never-read and overwritten assignments"
    order = 30

    def run(self, program):
        # repeat: removing "t = a * b" can make a and b never-read too
        while True:
            read = reads_of(program)
            changed = False
            for func in program.functions:
                changed |= self.clean(func.body, read)
            changed |= self.clean(program.body, read)
            if not changed:
                return program

    def clean(self, block, read):
        """Clean one statement list in place.  Returns True if anything was removed."""
        changed = False
        dead = {}     # index -> metric name
        pending = {}  # name -> index of its latest assignment that was not read yet

        for i, stmt in enumerate(block):
            # control flow ends the straight-line run; inner blocks are separate runs
            if isinstance(stmt, (If, While, For)):
                pending.clear()
                if isinstance(stmt, If):
                    changed |= self.clean(stmt.then_body, read)
                    changed |= self.clean(stmt.else_body, read)
                else:
                    changed |= self.clean(stmt.body, read)
                if isinstance(stmt, For):
                    changed |= self.clean_for_header(stmt, read)
                continue

            call = has_call(stmt)
            if call or isinstance(stmt, Return):
                pending.clear()  # do not reason across calls or returns
            for name in reads_of(stmt):
                pending.pop(name, None)

            name, _ = written_scalar(stmt)
            if name is None:
                continue
            if name in pending:
                dead[pending.pop(name)] = "dead_overwritten"
            if call:
                continue  # the call must still happen
            if name not in read:
                dead[i] = "dead_never_read"
            else:
                pending[name] = i

        if not dead:
            return changed

        kept = []
        for i, stmt in enumerate(block):
            if i not in dead:
                kept.append(stmt)
                continue
            self.count(dead[i])
            if isinstance(stmt, VarDecl):
                stmt.init = None
                kept.append(stmt)
        block[:] = kept
        return True

    def clean_for_header(self, loop, read):
        """init / step of a 'for': only the never-read case applies."""
        changed = False
        for part in ("init", "step"):
            stmt = getattr(loop, part)
            if stmt is None:
                continue
            name, value = written_scalar(stmt)
            if name is not None and name not in read and not has_call(value):
                setattr(loop, part, None)
                self.count("dead_never_read")
                changed = True
        return changed

    def count(self, case):
        self.bump(case)
        self.bump("dead_assignments_removed")


PASS = DeadCodeElimination
