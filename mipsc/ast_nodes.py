"""
ast_nodes.py -- THE AST CONTRACT.  FROZEN after Dec 13.

Everybody codes against these classes (parser builds them, codegen reads them,
AST passes rewrite them).  Changing a node later breaks 4 other people, so any
change needs a PR that all 5 members approve.

Conventions
-----------
* Declarations are STATEMENTS inside Program.body / FuncDef.body (codegen hoists
  them into .data).  `int x = 3;` is VarDecl("x", Const(3)) -- treat it as an
  assignment when you write CF / DCE / propagation logic.
* Conditions of if / while / for / ternary are always `Compare` nodes.
* BinOp.op is one of '+', '-', '*'  and '<<'.  '<<' is NEVER produced by the
  parser; only strength reduction (sr) creates it, and its right operand must
  be a Const (codegen emits `sll rd, rs, k`).
* Every node has `.line` (source line, keyword-only, ignored by ==), so two
  trees compare equal if they have the same structure.  Handy in unit tests.
* AST passes may mutate in place or build new nodes, but must return the root.
"""
from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import Iterator, List, Optional, Union

INT32_MIN = -(2 ** 31)
INT32_MAX = 2 ** 31 - 1


def wrap32(v: int) -> int:
    """Wrap a Python int to signed 32-bit, exactly like MIPS add/sub/mul do.
    Constant folding MUST use this or it will disagree with MARS on overflow."""
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v & 0x80000000 else v


@dataclass
class Node:
    line: int = field(default=0, kw_only=True, compare=False, repr=False)


# ------------------------------------------------------------------ expressions
@dataclass
class Const(Node):
    value: int


@dataclass
class Var(Node):
    name: str


@dataclass
class ArrayAccess(Node):
    name: str
    index: "Expr"


@dataclass
class BinOp(Node):
    op: str  # '+', '-', '*', '<<'
    left: "Expr"
    right: "Expr"


@dataclass
class Compare(Node):
    op: str  # '<', '>', '<=', '>=', '==', '!='
    left: "Expr"
    right: "Expr"


@dataclass
class Ternary(Node):
    cond: Compare
    then_expr: "Expr"
    else_expr: "Expr"


@dataclass
class Call(Node):
    name: str
    args: List["Expr"]


# ------------------------------------------------------------------- statements
@dataclass
class VarDecl(Node):
    name: str
    init: Optional["Expr"] = None


@dataclass
class ArrayDecl(Node):
    name: str
    size: int


@dataclass
class Assign(Node):
    target: Union[Var, ArrayAccess]
    value: "Expr"


@dataclass
class If(Node):
    cond: Compare
    then_body: List["Stmt"]
    else_body: List["Stmt"] = field(default_factory=list)


@dataclass
class While(Node):
    cond: Compare
    body: List["Stmt"]


@dataclass
class For(Node):
    init: Optional[Assign]
    cond: Optional[Compare]
    step: Optional[Assign]
    body: List["Stmt"]


@dataclass
class Return(Node):
    value: "Expr"


@dataclass
class Print(Node):
    value: "Expr"


@dataclass
class ExprStmt(Node):
    expr: "Expr"  # a bare function call used as a statement


@dataclass
class FuncDef(Node):
    name: str
    params: List[str]
    body: List["Stmt"]


@dataclass
class Program(Node):
    functions: List[FuncDef]
    body: List["Stmt"]  # the statements of main, in source order


Expr = Union[Const, Var, ArrayAccess, BinOp, Compare, Ternary, Call]
Stmt = Union[VarDecl, ArrayDecl, Assign, If, While, For, Return, Print, ExprStmt]


# --------------------------------------------------------------------- helpers
def iter_child_nodes(node: Node) -> Iterator[Node]:
    for f in fields(node):
        v = getattr(node, f.name)
        if isinstance(v, Node):
            yield v
        elif isinstance(v, list):
            for item in v:
                if isinstance(item, Node):
                    yield item


class NodeVisitor:
    """Read-only walk.  Define visit_<ClassName>(self, node); call
    self.generic_visit(node) inside it to keep descending."""

    def visit(self, node: Node):
        return getattr(self, "visit_" + type(node).__name__, self.generic_visit)(node)

    def generic_visit(self, node: Node):
        for child in iter_child_nodes(node):
            self.visit(child)


class NodeTransformer(NodeVisitor):
    """Rewriting walk (same idea as Python's ast.NodeTransformer).
    visit_X returns: a Node (replace), None (delete -- only inside a list),
    or a list of Nodes (splice into the enclosing list)."""

    def generic_visit(self, node: Node):
        for f in fields(node):
            old = getattr(node, f.name)
            if isinstance(old, Node):
                setattr(node, f.name, self.visit(old))
            elif isinstance(old, list):
                new: list = []
                for item in old:
                    if not isinstance(item, Node):
                        new.append(item)
                        continue
                    r = self.visit(item)
                    if r is None:
                        continue
                    new.extend(r) if isinstance(r, list) else new.append(r)
                old[:] = new
        return node


def dump(node: Node, indent: int = 0) -> str:
    """Pretty tree printer (used by `compiler.py --dump-ast`)."""

    def is_child(v):
        return isinstance(v, Node) or (isinstance(v, list) and any(isinstance(i, Node) for i in v))

    pad = "  " * indent
    scalars = [
        f"{f.name}={getattr(node, f.name)!r}"
        for f in fields(node)
        if f.name != "line" and not is_child(getattr(node, f.name))
    ]
    out = [f"{pad}{type(node).__name__}({', '.join(scalars)})"]
    for f in fields(node):
        v = getattr(node, f.name)
        if isinstance(v, Node):
            out.append(f"{pad}  .{f.name}:")
            out.append(dump(v, indent + 2))
        elif is_child(v):
            out.append(f"{pad}  .{f.name}:")
            out.extend(dump(i, indent + 2) for i in v if isinstance(i, Node))
    return "\n".join(out)
