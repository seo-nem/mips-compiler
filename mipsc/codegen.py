"""
codegen.py -- Part 1 (naive baseline).  M3: expressions/assign/print/data (DONE here as the
pattern).  M4: If/While/For/Ternary.  M5: arrays check, functions, Return, Call.

THE BASELINE RULES (every optimization is measured against this, keep it dumb):
  1. every variable lives in memory (.data label  v_<name>)
  2. every use  -> lw  into a temp register;  every constant -> li
  3. every result is computed into a FRESH temp, then sw'd back to memory
  4. temps are handed out round-robin ($t0..$t9) so the spec example comes out exactly:
        y = (x + 2) * 4;   ->  lw $t0, v_x / li $t1, 2 / add $t2,$t0,$t1 /
                               li $t3, 4 / mul $t4,$t2,$t3 / sw $t4, v_y
Why `v_` prefix?  A user variable called `b`, `j`, `add`... would collide with a MARS mnemonic.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, List

from .ast_nodes import (ArrayAccess, ArrayDecl, Assign, BinOp, Call, Compare, Const,
                        ExprStmt, For, If, Node, NodeVisitor, Print, Program, Return,
                        Ternary, Var, VarDecl, While)
from .errors import CompileError

VAR_PREFIX = "v_"
FUNC_PREFIX = "f_"


def mangle(name: str) -> str:
    return VAR_PREFIX + name


def unmangle(label: str) -> str:
    return label[len(VAR_PREFIX):] if label.startswith(VAR_PREFIX) else label


@dataclass
class CodegenOptions:
    """Switches that 'codegen'-stage passes (isel, optionally sr) flip in configure()."""
    use_immediates: bool = False      # isel: addi/slti/andi instead of li + add
    use_zero_register: bool = False   # isel: $zero instead of `li r, 0`


class _DeclCollector(NodeVisitor):
    def __init__(self):
        self.scalars: List[str] = []
        self.arrays: Dict[str, int] = {}

    def visit_VarDecl(self, n: VarDecl):
        if n.name not in self.scalars:
            self.scalars.append(n.name)

    def visit_ArrayDecl(self, n: ArrayDecl):
        self.arrays[n.name] = n.size


# inverse branch: jump to the false label when the comparison is NOT true
_INVERSE_BRANCH = {"<": "bge", ">": "ble", "<=": "bgt", ">=": "blt", "==": "bne", "!=": "beq"}
_ARITH = {"+": "add", "-": "sub", "*": "mul"}


class CodeGenerator:
    TEMPS = [f"$t{i}" for i in range(10)]

    def __init__(self, opts: CodegenOptions | None = None):
        self.opts = opts or CodegenOptions()
        self.text: List[str] = []
        self.free: Deque[str] = deque(self.TEMPS)
        self.scalars: List[str] = []
        self.arrays: Dict[str, int] = {}
        self._labels = 0
        self.current_func: str | None = None

    # ------------------------------------------------------------ entry point
    def generate(self, program: Program) -> List[str]:
        dc = _DeclCollector()
        # Main and each function have separate variable scopes (see semantic.py).
        for stmt in program.body:
            dc.visit(stmt)
        self.scalars, self.arrays = dc.scalars, dc.arrays
        function_storage = []
        for fn in program.functions:
            local = _DeclCollector()
            for stmt in fn.body:
                local.visit(stmt)
            for name in dict.fromkeys(fn.params + local.scalars):
                function_storage.append(f"{self.local_label(fn.name, name)}: .word 0")
            for name, size in local.arrays.items():
                function_storage.append(f"{self.local_label(fn.name, name)}: .space {size * 4}")

        self.label("main")
        for s in program.body:
            self.stmt(s)
        self.emit("li $v0, 10")    # exit
        self.emit("syscall")
        for fn in program.functions:
            self.func(fn)

        out = [".data"]
        out += [f"{mangle(n)}: .word 0" for n in self.scalars]
        out += [f"{mangle(n)}: .space {size * 4}" for n, size in self.arrays.items()]
        out += function_storage
        out += [".text", ".globl main"] + self.text
        return out

    # ---------------------------------------------------------------- helpers
    def emit(self, s: str):
        self.text.append("    " + s)

    def label(self, name: str):
        self.text.append(f"{name}:")

    def new_label(self, prefix: str) -> str:
        self._labels += 1
        return f"L_{prefix}{self._labels}"

    def alloc(self) -> str:
        if not self.free:
            raise CompileError("expression too complex (out of temporary registers)")
        return self.free.popleft()

    def release(self, r: str):
        self.free.append(r)

    @staticmethod
    def local_label(function: str, name: str) -> str:
        # Different functions can have a parameter with the same name.
        return f"local_{len(function)}_{function}_{name}"

    def address(self, name: str) -> str:
        return self.local_label(self.current_func, name) if self.current_func else mangle(name)

    # ------------------------------------------------------------ expressions
    def gen_expr(self, e: Node) -> str:
        """Emit code for e, return the temp register holding the value."""
        if isinstance(e, Const):
            r = self.alloc()
            self.emit(f"li {r}, {e.value}")
            return r
        if isinstance(e, Var):
            r = self.alloc()
            self.emit(f"lw {r}, {self.address(e.name)}")
            return r
        if isinstance(e, ArrayAccess):
            idx = self.gen_expr(e.index)
            off = self.alloc()
            self.emit(f"sll {off}, {idx}, 2")
            self.release(idx)
            r = self.alloc()
            self.emit(f"lw {r}, {self.address(e.name)}({off})")
            self.release(off)
            return r
        if isinstance(e, BinOp):
            if e.op == "<<":   # only produced by the sr pass; right side is a Const
                assert isinstance(e.right, Const), "'<<' needs a constant shift amount"
                l = self.gen_expr(e.left)
                res = self.alloc()
                self.emit(f"sll {res}, {l}, {e.right.value}")
                self.release(l)
                return res
            l = self.gen_expr(e.left)
            r = self.gen_expr(e.right)
            res = self.alloc()
            self.emit(f"{_ARITH[e.op]} {res}, {l}, {r}")
            self.release(l)
            self.release(r)
            return res
        if isinstance(e, Ternary):
            raise NotImplementedError("TODO(M4): ternary  (use gen_cond with an else-label)")
        if isinstance(e, Call):
            return self.gen_call(e)
        raise CompileError(f"cannot generate code for {type(e).__name__}", getattr(e, "line", 0))

    def gen_call(self, call: Call) -> str:
        if len(call.args) > 4:
            raise CompileError("function calls support at most four arguments", call.line)
        if self.current_func:
            raise CompileError("only main may call functions", call.line)

        # Evaluate every argument before filling $a0-$a3. A nested argument
        # expression can itself call a function and overwrite these registers.
        args = [self.gen_expr(arg) for arg in call.args]
        for i, reg in enumerate(args):
            self.emit(f"move $a{i}, {reg}")
            self.release(reg)

        # A call may overwrite any $t register. Save operands that a surrounding
        # expression still needs; no recursive callee frames are required.
        live = [r for r in self.TEMPS if r not in self.free]
        if live:
            self.emit(f"addiu $sp, $sp, {-4 * len(live)}")
            for i, reg in enumerate(live):
                self.emit(f"sw {reg}, {4 * i}($sp)")
        self.emit(f"jal {FUNC_PREFIX}{call.name}")
        if live:
            for i, reg in enumerate(live):
                self.emit(f"lw {reg}, {4 * i}($sp)")
            self.emit(f"addiu $sp, $sp, {4 * len(live)}")
        result = self.alloc()
        self.emit(f"move {result}, $v0")
        return result

    def gen_cond(self, c: Compare, false_label: str):
        """Fall through when the condition is TRUE, jump to false_label when FALSE."""
        l = self.gen_expr(c.left)
        r = self.gen_expr(c.right)
        self.emit(f"{_INVERSE_BRANCH[c.op]} {l}, {r}, {false_label}")
        self.release(l)
        self.release(r)

    # ------------------------------------------------------------- statements
    def stmt(self, s: Node):
        handler = getattr(self, "stmt_" + type(s).__name__, None)
        if handler is None:
            raise NotImplementedError(f"codegen for {type(s).__name__}")
        handler(s)

    def stmt_VarDecl(self, s: VarDecl):
        if s.init is not None:
            self.stmt_Assign(Assign(Var(s.name, line=s.line), s.init, line=s.line))

    def stmt_ArrayDecl(self, s: ArrayDecl):
        pass  # storage reserved in .data

    def stmt_Assign(self, s: Assign):
        val = self.gen_expr(s.value)
        if isinstance(s.target, Var):
            self.emit(f"sw {val}, {self.address(s.target.name)}")
        else:
            idx = self.gen_expr(s.target.index)
            off = self.alloc()
            self.emit(f"sll {off}, {idx}, 2")
            self.emit(f"sw {val}, {self.address(s.target.name)}({off})")
            self.release(idx)
            self.release(off)
        self.release(val)

    def stmt_Print(self, s: Print):
        r = self.gen_expr(s.value)
        self.emit(f"move $a0, {r}")
        self.emit("li $v0, 1")      # print int
        self.emit("syscall")
        self.emit("li $a0, 10")     # '\n'
        self.emit("li $v0, 11")     # print char
        self.emit("syscall")
        self.release(r)

    def stmt_If(self, s: If):
        raise NotImplementedError("TODO(M4): if/else  (gen_cond -> else label; j end)")

    def stmt_While(self, s: While):
        raise NotImplementedError("TODO(M4): while")

    def stmt_For(self, s: For):
        raise NotImplementedError("TODO(M4): for")

    def stmt_Return(self, s: Return):
        if not self.current_func:
            raise CompileError("return is only allowed inside a function", s.line)
        reg = self.gen_expr(s.value)
        self.emit(f"move $v0, {reg}")
        self.release(reg)
        self.emit("jr $ra")

    def stmt_ExprStmt(self, s: ExprStmt):
        reg = self.gen_expr(s.expr)
        self.release(reg)  # caller deliberately ignores the result

    def func(self, fn):
        if len(fn.params) > 4:
            raise CompileError("functions support at most four parameters", fn.line)
        self.current_func = fn.name
        self.free = deque(self.TEMPS)
        self.label(FUNC_PREFIX + fn.name)
        for i, param in enumerate(fn.params):
            # Keep parameters in memory just like ordinary variables.
            self.emit(f"sw $a{i}, {self.address(param)}")
        for stmt in fn.body:
            self.stmt(stmt)
        # A path that falls through returns zero; explicit returns use jr above.
        self.emit("li $v0, 0")
        self.emit("jr $ra")
        self.current_func = None
