from copy import deepcopy

from optimizations.dce import DeadCodeElimination
from mipsc.ast_nodes import (ArrayAccess, Assign, BinOp, Call, Compare, Const, If, Print,
                             Program, Var, VarDecl, While)


def run(body):
    # deepcopy: the pass edits in place, so the expected list must stay untouched
    return DeadCodeElimination().run(Program(functions=[], body=deepcopy(body))).body


def test_never_read_variable_and_vardecl_init_dropped():
    out = run([
        VarDecl("unused", Const(10)),
        Assign(Var("unused"), Const(20)),
        VarDecl("used", Const(3)),
        Print(Var("used")),
    ])
    assert out == [VarDecl("unused"), VarDecl("used", Const(3)), Print(Var("used"))]


def test_chain_of_dead_variables():
    out = run([
        VarDecl("a", Const(3)),
        VarDecl("t", BinOp("*", Var("a"), Var("a"))),
        Print(Const(0)),
    ])
    assert out == [VarDecl("a"), VarDecl("t"), Print(Const(0))]


def test_overwritten_assignment_in_straight_line_block():
    out = run([
        VarDecl("x"),
        Assign(Var("x"), Const(5)),
        Assign(Var("x"), Const(7)),
        Print(Var("x")),
    ])
    assert out == [VarDecl("x"), Assign(Var("x"), Const(7)), Print(Var("x"))]


def test_must_keep_call_in_rhs():
    body = [VarDecl("t"), Assign(Var("t"), Call("helper", [Const(1)])), Print(Const(0))]
    assert run(list(body)) == body


def test_must_keep_read_between_two_assignments():
    body = [
        VarDecl("x", Const(1)),
        Print(Var("x")),
        Assign(Var("x"), Const(2)),
        Print(Var("x")),
    ]
    assert run(list(body)) == body


def test_must_keep_variable_read_in_while():
    body = [
        VarDecl("n", Const(3)),
        While(Compare(">", Var("n"), Const(0)),
              [Assign(Var("n"), BinOp("-", Var("n"), Const(1)))]),
    ]
    out = run(body)
    assert out[0] == VarDecl("n", Const(3))
    assert len(out[1].body) == 1


def test_stops_at_if_boundary_and_keeps_array_store():
    body = [
        VarDecl("x", Const(1)),
        If(Compare("<", Const(1), Const(2)), [Print(Var("x"))]),
        Assign(Var("x"), Const(2)),
        Print(Var("x")),
        Assign(ArrayAccess("a", Const(0)), Const(42)),
    ]
    assert run(list(body)) == body
