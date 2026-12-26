from __future__ import annotations

from typing import Dict, Optional, Sequence, Tuple

from .ast_nodes import (
    ArrayAccess,
    ArrayDecl,
    Assign,
    BinOp,
    Call,
    Compare,
    Const,
    ExprStmt,
    For,
    FuncDef,
    If,
    Node,
    Print,
    Program,
    Return,
    Ternary,
    Var,
    VarDecl,
    While,
)
from .errors import SemanticError

Symbol = Tuple[str, Optional[int]]  # ("var", None) | ("array", size)


def _has_return(stmts: Sequence[Node]) -> bool:
    """Return True if any Return statement appears anywhere in `stmts`."""
    for stmt in stmts:
        if isinstance(stmt, Return):
            return True
        if isinstance(stmt, If):
            if _has_return(stmt.then_body) or _has_return(stmt.else_body or ()):
                return True
        elif isinstance(stmt, (While, For)):
            if _has_return(stmt.body):
                return True
    return False


class SemanticChecker:
    """Runs static semantic checks over a parsed Program AST."""

    def __init__(self, program: Program) -> None:
        self.program = program
        self.functions: Dict[str, FuncDef] = {}
        self.scope: Dict[str, Symbol] = {}
        self.current_func: Optional[FuncDef] = None

    # ------------------------------------------------------------------ driver
    def check(self) -> None:
        # Pass 1: register all functions so main can call functions defined later.
        for fn in self.program.functions:
            if fn.name in self.functions:
                self.error(f"function '{fn.name}' is defined twice", fn.line)
            self.functions[fn.name] = fn

        # Pass 2: check main body.
        self.scope, self.current_func = {}, None
        self.block(self.program.body)

        # Pass 3: check each function in an isolated scope with its parameters.
        for fn in self.program.functions:
            self._check_function(fn)

    def _check_function(self, fn: FuncDef) -> None:
        self.scope, self.current_func = {}, fn
        for param in fn.params:
            if param in self.scope:
                self.error(
                    f"parameter '{param}' of '{fn.name}' is declared twice",
                    fn.line,
                )
            self.scope[param] = ("var", None)

        self.block(fn.body)
        if not _has_return(fn.body):
            self.error(f"function '{fn.name}' has no return statement", fn.line)

    def error(self, message: str, line: int) -> None:
        raise SemanticError(message, line)

    # ------------------------------------------------------------- statements
    def block(self, stmts: Optional[Sequence[Node]]) -> None:
        if not stmts:
            return
        for s in stmts:
            self.stmt(s)

    def stmt(self, s: Node) -> None:
        if isinstance(s, VarDecl):
            # Check initializer before declaring so `int x = x;` is rejected.
            if s.init is not None:
                self.expr(s.init)
            self.declare(s.name, ("var", None), s.line)

        elif isinstance(s, ArrayDecl):
            if s.size <= 0:
                self.error(f"array '{s.name}' must have a positive size", s.line)
            self.declare(s.name, ("array", s.size), s.line)

        elif isinstance(s, Assign):
            self.assign_target(s.target)
            self.expr(s.value)

        elif isinstance(s, If):
            self.condition(s.cond)
            self.block(s.then_body)
            self.block(s.else_body)

        elif isinstance(s, While):
            self.condition(s.cond)
            self.block(s.body)

        elif isinstance(s, For):
            if s.init is not None:
                self.stmt(s.init)
            if s.cond is not None:
                self.condition(s.cond)
            if s.step is not None:
                self.stmt(s.step)
            self.block(s.body)

        elif isinstance(s, Print):
            self.expr(s.value)

        elif isinstance(s, Return):
            if self.current_func is None:
                self.error("'return' is only allowed inside a function", s.line)
            if s.value is None:
                self.error("'return' requires a value", s.line)
            self.expr(s.value)

        elif isinstance(s, ExprStmt):
            if not isinstance(s.expr, Call):
                self.error("only a function call can be used as a statement", s.line)
            self.expr(s.expr)

        else:
            self.error(f"unknown statement {type(s).__name__}", getattr(s, "line", 0))

    # ---------------------------------------------------------- symbol helpers
    def declare(self, name: str, symbol: Symbol, line: int) -> None:
        if name in self.scope:
            self.error(f"'{name}' is already declared", line)
        self.scope[name] = symbol

    def lookup(self, name: str, line: int) -> Symbol:
        if name not in self.scope:
            self.error(f"'{name}' is not declared", line)
        return self.scope[name]

    def _require_scalar(self, node: Var) -> None:
        kind, _ = self.lookup(node.name, node.line)
        if kind == "array":
            self.error(f"array '{node.name}' used without an index", node.line)

    def assign_target(self, t: Node) -> None:
        if isinstance(t, Var):
            self._require_scalar(t)
        elif isinstance(t, ArrayAccess):
            self.expr(t)
        else:
            self.error("invalid assignment target", getattr(t, "line", 0))

    def condition(self, c: Node) -> None:
        if not isinstance(c, Compare):
            self.error(
                "a condition must be a comparison such as a < b",
                getattr(c, "line", 0),
            )
        self.expr(c, allow_compare=True)

    # ------------------------------------------------------------ expressions
    def expr(self, e: Node, allow_compare: bool = False) -> None:
        if isinstance(e, Const):
            return

        if isinstance(e, Var):
            self._require_scalar(e)

        elif isinstance(e, ArrayAccess):
            kind, size = self.lookup(e.name, e.line)
            if kind != "array":
                self.error(f"'{e.name}' is not an array", e.line)
            self.expr(e.index)
            if isinstance(e.index, Const) and not (0 <= e.index.value < size):
                self.error(
                    f"index {e.index.value} is outside array '{e.name}' (size {size})",
                    e.line,
                )

        elif isinstance(e, BinOp):
            self.expr(e.left)
            self.expr(e.right)

        elif isinstance(e, Compare):
            if not allow_compare:
                self.error(
                    "a comparison can only be used as a condition "
                    "(if / while / for / ternary)",
                    e.line,
                )
            self.expr(e.left)
            self.expr(e.right)

        elif isinstance(e, Ternary):
            self.condition(e.cond)
            self.expr(e.then_expr)
            self.expr(e.else_expr)

        elif isinstance(e, Call):
            self.call(e)

        else:
            self.error(f"unknown expression {type(e).__name__}", getattr(e, "line", 0))

    def call(self, c: Call) -> None:
        if self.current_func is not None:
            self.error(
                f"function '{self.current_func.name}' calls '{c.name}': "
                "only main may call functions",
                c.line,
            )
        if c.name not in self.functions:
            self.error(f"function '{c.name}' is not defined", c.line)
        fn = self.functions[c.name]
        if len(c.args) != len(fn.params):
            self.error(
                f"function '{c.name}' expects {len(fn.params)} argument(s) "
                f"but got {len(c.args)}",
                c.line,
            )
        for arg in c.args:
            self.expr(arg)


def check_semantics(program: Program) -> None:
    """Entry point used by pipeline.py; raises SemanticError if invalid."""
    SemanticChecker(program).check()