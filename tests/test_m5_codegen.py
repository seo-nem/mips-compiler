"""M5 tests against the team's frozen AST (no unfinished parser required)."""
import pytest

from mipsc.ast_nodes import (ArrayAccess, ArrayDecl, Assign, BinOp, Call, Const,
                            ExprStmt, FuncDef, Print, Program, Return, Var, VarDecl)
from mipsc.codegen import CodeGenerator
from mipsc.errors import CompileError
from mipsc.semantic import check_semantics


def compile_ast(program):
    check_semantics(program)
    return "\n".join(CodeGenerator().generate(program))


def twice():
    return FuncDef("twice", ["n"], [Return(BinOp("*", Var("n"), Const(2)))])


def test_function_call_and_return():
    asm = compile_ast(Program([twice()], [Print(Call("twice", [Const(10)]))]))
    assert "jal f_twice" in asm
    assert "f_twice:" in asm and "sw $a0, local_5_twice_n" in asm
    assert "move $v0," in asm and "jr $ra" in asm


def test_local_and_main_names_do_not_alias():
    f = FuncDef("get", ["n"], [VarDecl("x", Var("n")), Return(Var("x"))])
    asm = compile_ast(Program([f], [VarDecl("x", Const(7)), Print(Call("get", [Const(3)])), Print(Var("x"))]))
    assert "v_x: .word 0" in asm and "local_3_get_x: .word 0" in asm


def test_array_address_is_index_times_four():
    asm = compile_ast(Program([twice()], [ArrayDecl("a", 3), Assign(ArrayAccess("a", Const(2)), Call("twice", [Const(30)])), Print(ArrayAccess("a", Const(2)))]))
    assert "v_a: .space 12" in asm and "sll" in asm
    assert "v_a($t" in asm


def test_function_local_array():
    f = FuncDef("element", ["n"], [ArrayDecl("a", 2), Assign(ArrayAccess("a", Const(1)), Var("n")), Return(ArrayAccess("a", Const(1)))])
    asm = compile_ast(Program([f], [Print(Call("element", [Const(42)]))]))
    assert "local_7_element_a: .space 8" in asm
    assert "local_7_element_a($t" in asm


def test_live_operand_is_saved_across_call():
    asm = compile_ast(Program([twice()], [Print(BinOp("+", Const(5), Call("twice", [Const(10)])))]))
    assert "addiu $sp, $sp, -4" in asm and "addiu $sp, $sp, 4" in asm
    assert "sw $t0, 0($sp)" in asm and "lw $t0, 0($sp)" in asm


def test_call_as_statement_can_ignore_return():
    asm = compile_ast(Program([twice()], [ExprStmt(Call("twice", [Const(4)])), Print(Const(1))]))
    assert "jal f_twice" in asm


def test_too_many_parameters_error():
    f = FuncDef("many", ["a", "b", "c", "d", "e"], [Return(Var("a"))], line=3)
    with pytest.raises(CompileError, match="at most four"):
        compile_ast(Program([f], []))
