"""Check MARS output parsing without launching Java during pytest."""
from pathlib import Path
from types import SimpleNamespace

import pytest

import run_tests


@pytest.mark.parametrize("last_line", ["39", "Instruction count: 39"])
def test_count_is_last_line(monkeypatch, last_line):
    monkeypatch.setattr(run_tests.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0, stdout=f"35\n\n{last_line}\n", stderr=""))
    assert run_tests.run_mars("Mars.jar", Path("sample9.asm"), 10) == (True, "35", 39)


def test_assembly_error_is_not_pass(monkeypatch):
    monkeypatch.setattr(run_tests.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=1, stdout="", stderr="Error in file.asm line 5"))
    assert run_tests.run_mars("Mars.jar", Path("bad.asm"), 10)[0] is False


def test_no_instruction_count_is_not_pass(monkeypatch):
    monkeypatch.setattr(run_tests.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=0, stdout="No count available\n", stderr=""))
    assert run_tests.run_mars("Mars.jar", Path("bad.asm"), 10)[0] is False
