"""Reference pass + pipeline sanity check.  `--opt noop` must change NOTHING.
Copy this file's shape when you start your own pass."""
from mipsc.ast_nodes import NodeVisitor
from .base import ASTPass


class _Count(NodeVisitor):
    n = 0

    def generic_visit(self, node):
        self.n += 1
        super().generic_visit(node)


class NoOpAST(ASTPass):
    flag = "noop"
    description = "does nothing (pipeline sanity check)"
    internal = True
    order = 0

    def run(self, program):
        c = _Count()
        c.visit(program)
        self.stats["ast_nodes_seen"] = c.n
        return program


PASS = NoOpAST
