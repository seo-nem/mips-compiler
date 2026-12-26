"""M5 optimization tests: use hand-written MIPS until M2's parser is ready."""
import pytest

from mipsc.mips_ir import parse_asm
from optimizations.ldst import RedundantLoadStore


def run(asm):
    p = RedundantLoadStore()
    optimized = p.run(parse_asm(asm))
    return [line.code for line in optimized], p.stats


def test_redundant_load_becomes_move():
    result, stats = run("lw $t0, v_x\nlw $t1, v_x")
    assert result == ["lw $t0, v_x", "move $t1, $t0"]
    assert stats["lw_removed"] == 1


def test_same_register_load_removed():
    assert run("lw $t0, v_x\nlw $t0, v_x")[0] == ["lw $t0, v_x"]


def test_overwritten_store_removed():
    result, stats = run("sw $t0, v_x\nli $t1, 8\nsw $t1, v_x")
    assert result == ["li $t1, 8", "sw $t1, v_x"]
    assert stats["sw_removed"] == 1


def test_read_prevents_store_removal():
    result, stats = run("sw $t0, v_x\nlw $t2, v_x\nsw $t1, v_x")
    assert result == ["sw $t0, v_x", "move $t2, $t0", "sw $t1, v_x"]
    assert stats["sw_removed"] == 0


@pytest.mark.parametrize("barrier", ["L:", "beq $t0, $zero, L", "j L", "jal f_twice", "syscall", "sw $t2, v_a($t3)", "lw $t2, 0($sp)"])
def test_barriers_clear_state(barrier):
    result, stats = run(f"lw $t0, v_x\n{barrier}\nlw $t1, v_x")
    assert result[-1] == "lw $t1, v_x"
    assert stats["lw_removed"] == 0


def test_register_overwrite_invalidates_cache():
    assert run("lw $t0, v_x\nli $t0, 7\nlw $t1, v_x")[0][-1] == "lw $t1, v_x"


def test_store_invalidates_old_copies():
    result, stats = run("lw $t0, v_x\nlw $t1, v_x\nsw $t2, v_x\nlw $t3, v_x")
    assert result[-1] == "move $t3, $t2"
    assert stats["lw_removed"] == 2


def test_zero_is_not_changed_by_load():
    result, stats = run("lw $zero, v_x\nlw $t0, v_x")
    assert result == ["lw $zero, v_x", "lw $t0, v_x"]
    assert stats["lw_removed"] == 0
