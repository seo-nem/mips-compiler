from copy import deepcopy

from optimizations.uce import UnreachableCodeElimination
from mipsc.ast_nodes import (Assign, Compare, Const, For, If, Print, Program, Return,
                             Var, VarDecl, While)


def run(body):
    program = Program(functions=[], body=deepcopy(body))
    return UnreachableCodeElimination().run(program).body


def test_false_if_is_removed():
    out = run([If(Compare(">", Const(3), Const(5)), [Print(Const(1))]), Print(Const(2))])
    assert out == [Print(Const(2))]


def test_true_if_keeps_only_then_branch():
    out = run([If(Compare("<", Const(3), Const(5)), [Print(Const(1))], [Print(Const(2))])])
    assert out == [Print(Const(1))]


def test_false_while_keeps_declaration():
    out = run([While(Compare("==", Const(1), Const(2)), [VarDecl("y", Const(4))]),
               Print(Const(0))])
    assert out == [VarDecl("y"), Print(Const(0))]


def test_false_for_keeps_init():
    init = Assign(Var("i"), Const(0))
    out = run([For(init, Compare(">", Const(0), Const(1)), None, [Print(Const(1))])])
    assert out == [init]


def test_code_after_return_is_removed():
    out = run([Return(Const(1)), Print(Const(2))])
    assert out == [Return(Const(1))]


def test_must_not_fire_on_variable_condition():
    body = [If(Compare(">", Var("x"), Const(5)), [Print(Const(1))]),
            While(Compare("<", Var("x"), Const(0)), [Print(Const(2))])]
    assert run(body) == body


def test_one_returning_branch_is_not_enough():
    body = [If(Compare(">", Var("x"), Const(0)), [Return(Const(1))]), Return(Const(2))]
    assert run(body) == body
