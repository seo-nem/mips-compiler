"""Run with:  python -m pytest -q      (shows the pattern for unit-testing a pass with a HAND-BUILT AST,
so owners do not need the parser to start working)"""
from mipsc.ast_nodes import (Assign, BinOp, Const, Program, Var, VarDecl, dump, wrap32)
from mipsc.codegen import CodeGenerator
from mipsc.mips_ir import count_instructions, parse_asm
from optimizations import discover


def spec_example():
    # int x; int y; y = (x + 2) * 4;
    return Program(functions=[], body=[
        VarDecl("x"), VarDecl("y"),
        Assign(Var("y"), BinOp("*", BinOp("+", Var("x"), Const(2)), Const(4))),
    ])


def test_all_five_flags_discovered():
    assert {"cf", "dce", "sr", "peep", "ldst"} <= set(discover())


def test_baseline_matches_spec_example():
    lines = parse_asm("\n".join(CodeGenerator().generate(spec_example())))
    body = [l.code for l in lines if l.kind == "instr"][:6]
    assert body == ["lw $t0, v_x", "li $t1, 2", "add $t2, $t0, $t1",
                    "li $t3, 4", "mul $t4, $t2, $t3", "sw $t4, v_y"]
    assert count_instructions(lines) == 8   # 6 + exit syscall pair


def test_noop_pass_changes_nothing():
    p = discover()["noop"]()
    prog = spec_example()
    before = dump(prog)
    assert dump(p.run(prog)) == before
    assert p.stats["ast_nodes_seen"] > 0


def test_wrap32():
    assert wrap32(2**31) == -(2**31)
    assert wrap32(65536 * 65536) == 0
