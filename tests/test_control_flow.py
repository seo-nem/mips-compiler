import os
import shutil
import subprocess
from pathlib import Path

import pytest

from mipsc.ast_nodes import (Assign, BinOp, Compare, Const, For, If, Print, Program,
                             Ternary, Var, VarDecl, While)
from mipsc.codegen import CodeGenerator
from mipsc.mips_ir import parse_asm, render
from optimizations.peep import Peephole

ROOT = Path(__file__).resolve().parents[1]
JARS = [os.environ.get("MARS_JAR"), ROOT / "Mars.jar", ROOT / "Mars45.jar"]
JAR = next((str(j) for j in JARS if j and Path(j).is_file()), None)

pytestmark = pytest.mark.skipif(not (JAR and shutil.which("java")), reason="needs Java and Mars.jar")


def check(tmp_path, body, expected):
    lines = parse_asm("\n".join(CodeGenerator().generate(Program(functions=[], body=body))))
    for name, code in (("base", lines), ("peep", Peephole().run(lines))):
        asm = tmp_path / f"{name}.asm"
        asm.write_text(render(code))
        p = subprocess.run(["java", "-jar", JAR, "nc", str(asm)],
                           capture_output=True, text=True, timeout=20)
        assert p.stdout.split() == [str(v) for v in expected], (name, p.stdout)


def inc(name, by=1):
    return Assign(Var(name), BinOp("+", Var(name), Const(by)))


@pytest.mark.parametrize("op", ["<", ">", "<=", ">=", "==", "!="])
def test_all_comparisons_if_else_and_ternary(tmp_path, op):
    body, expected = [VarDecl("r")], []
    for a, b in ((1, 2), (2, 2), (3, 2), (-1, 1)):
        truth = eval(f"{a} {op} {b}")
        cond = Compare(op, Const(a), Const(b))
        body.append(If(cond, [Print(Const(1))], [Print(Const(0))]))
        body.append(Print(Ternary(cond, Const(7), Const(9))))
        body.append(Assign(Var("r"), Const(5)))
        body.append(If(cond, [Assign(Var("r"), Const(6))]))     # no else
        body.append(Print(Var("r")))
        expected += [1 if truth else 0, 7 if truth else 9, 6 if truth else 5]
    check(tmp_path, body, expected)


def test_while_including_zero_iterations(tmp_path):
    body = [
        VarDecl("i", Const(0)),
        While(Compare("<", Var("i"), Const(3)), [Print(Var("i")), inc("i")]),
        While(Compare("<", Var("i"), Const(0)), [Print(Const(99))]),
        Print(Var("i")),
    ]
    check(tmp_path, body, [0, 1, 2, 3])


def test_nested_for_with_ternary(tmp_path):
    body = [
        VarDecl("i"), VarDecl("j"), VarDecl("s", Const(0)),
        For(Assign(Var("i"), Const(0)), Compare("<", Var("i"), Const(4)), inc("i"), [
            For(Assign(Var("j"), Const(0)), Compare("<", Var("j"), Var("i")), inc("j"), [
                Assign(Var("s"), BinOp("+", Var("s"),
                       Ternary(Compare("==", Var("j"), Const(0)), Const(10), Var("j")))),
            ]),
        ]),
        Print(Var("s")),
    ]
    check(tmp_path, body, [34])


def test_nested_ternary_inside_expression(tmp_path):
    inner = Ternary(Compare(">", Const(5), Const(1)), Const(20), Const(30))
    outer = Ternary(Compare("==", Const(1), Const(2)), Const(100), inner)
    check(tmp_path, [Print(BinOp("+", Const(1), outer))], [21])


def test_for_with_empty_parts(tmp_path):
    body = [
        VarDecl("i", Const(0)),
        For(None, Compare("<", Var("i"), Const(2)), None, [Print(Var("i")), inc("i")]),
    ]
    check(tmp_path, body, [0, 1])
