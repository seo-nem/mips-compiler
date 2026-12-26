"""Optional MARS integration tests on the real team's AST and code generator.

Run with MARS_JAR set to a local Mars.jar and java on PATH. Hand-built ASTs
let M5 verify functions and arrays before the M2 parser and M4 loops are merged.
"""
import os
from pathlib import Path

import pytest

from mipsc.ast_nodes import (ArrayAccess, ArrayDecl, Assign, BinOp, Call, Const,
                            FuncDef, Print, Program, Return, Var, VarDecl)
from mipsc.codegen import CodeGenerator
from mipsc.mips_ir import count_instructions, parse_asm, render
from mipsc.semantic import check_semantics
from optimizations.ldst import RedundantLoadStore
from run_tests import run_mars


def sample9_ast():
    expr = BinOp("+", BinOp("*", Var("x"), Var("x")), Var("x"))
    return Program([], [VarDecl("x", Const(5)), VarDecl("y"), Assign(Var("y"), expr),
                        Assign(Var("y"), BinOp("+", expr, Var("x"))), Print(Var("y"))])


def function_array_smoke_ast():
    # Same calculations as sample10, deliberately without M4's unfinished loop.
    twice = FuncDef("twice", ["n"], [Return(BinOp("*", Var("n"), Const(2)))])
    body = [ArrayDecl("a", 3)]
    for i in range(3):
        body.append(Assign(ArrayAccess("a", Const(i)), Call("twice", [Const((i + 1) * 10)])))
    body.append(Print(ArrayAccess("a", Const(2))))
    return Program([twice], body)


def live_operand_ast():
    twice = FuncDef("twice", ["n"], [Return(BinOp("*", Var("n"), Const(2)))])
    return Program([twice], [Print(BinOp("+", Const(5), Call("twice", [Const(10)])))])


@pytest.mark.skipif(not os.environ.get("MARS_JAR"), reason="set MARS_JAR to run real simulator tests")
@pytest.mark.parametrize("name, build, expected", [
    ("sample9_ast", sample9_ast, "35"),
    ("function_array_smoke", function_array_smoke_ast, "60"),
    ("live_operand", live_operand_ast, "25"),
])
def test_mars_baseline_and_ldst(tmp_path, name, build, expected):
    jar = os.environ["MARS_JAR"]
    program = build()
    check_semantics(program)
    baseline = parse_asm("\n".join(CodeGenerator().generate(program)))
    p = RedundantLoadStore()
    optimized = p.run(baseline)
    base_path = tmp_path / f"{name}_baseline.asm"
    opt_path = tmp_path / f"{name}_ldst.asm"
    base_path.write_text(render(baseline))
    opt_path.write_text(render(optimized))
    b_ok, b_out, b_ic = run_mars(jar, base_path, 30)
    o_ok, o_out, o_ic = run_mars(jar, opt_path, 30)
    assert b_ok, b_out
    assert o_ok, o_out
    assert b_out == expected == o_out
    print(f"{name}: output={b_out!r}; static {count_instructions(baseline)}->{count_instructions(optimized)}; "
          f"executed {b_ic}->{o_ic}; {dict(p.stats)}")
