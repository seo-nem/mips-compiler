"""
mips_ir.py -- how MIPS passes see the program.

The code generator returns plain text lines; the pipeline wraps each one in a
MipsLine so a pass can ask "is this a label? what is the opcode? what are the
operands?" without writing its own regexes.  A MIPS pass takes a list of
MipsLine and returns a list of MipsLine.  Build new lines with MipsLine.instr()
/ MipsLine.label() or just MipsLine("    add $t0, $t1, $t2").
"""
from __future__ import annotations

from typing import List, Optional

BRANCH_OPS = {"beq", "bne", "blt", "ble", "bgt", "bge", "beqz", "bnez", "bltz", "blez", "bgtz", "bgez"}
JUMP_OPS = {"j", "jal", "jr", "jalr"}


class MipsLine:
    __slots__ = ("text",)

    def __init__(self, text: str):
        self.text = text.rstrip("\r\n")

    # -- constructors
    @classmethod
    def instr(cls, op: str, *args: str) -> "MipsLine":
        return cls(f"    {op} " + ", ".join(args) if args else f"    {op}")

    @classmethod
    def label(cls, name: str) -> "MipsLine":
        return cls(f"{name}:")

    # -- classification
    @property
    def code(self) -> str:
        """Line with the # comment stripped."""
        return self.text.split("#", 1)[0].strip()

    @property
    def kind(self) -> str:
        """'blank' | 'comment' | 'directive' | 'label' | 'instr'"""
        c = self.code
        if not c:
            return "comment" if self.text.strip() else "blank"
        if c.startswith("."):
            return "directive"
        if c.endswith(":"):
            return "label"
        head, sep, rest = c.partition(":")
        if sep and rest.strip().startswith("."):
            return "directive"          # data line such as  `v_x: .word 0`
        return "instr"                  # NOTE: codegen never puts `label: instr` on one line

    @property
    def op(self) -> Optional[str]:
        return self.code.split(None, 1)[0] if self.kind == "instr" else None

    @property
    def args(self) -> List[str]:
        if self.kind != "instr":
            return []
        parts = self.code.split(None, 1)
        return [a.strip() for a in parts[1].split(",")] if len(parts) > 1 else []

    @property
    def label_name(self) -> Optional[str]:
        return self.code[:-1].strip() if self.kind == "label" else None

    @property
    def is_branch(self) -> bool:
        return self.op in BRANCH_OPS

    @property
    def is_jump(self) -> bool:
        return self.op in JUMP_OPS

    @property
    def target(self) -> Optional[str]:
        """Label a branch / j / jal goes to (None for jr, jalr, non-control)."""
        if self.is_branch or self.op in ("j", "jal"):
            return self.args[-1]
        return None

    # -- misc
    def __eq__(self, other):
        return isinstance(other, MipsLine) and self.text == other.text

    def __hash__(self):
        return hash(self.text)

    def __repr__(self):
        return f"MipsLine({self.text!r})"


def parse_asm(text: str) -> List[MipsLine]:
    return [MipsLine(l) for l in text.splitlines()]


def render(lines: List[MipsLine]) -> str:
    return "\n".join(l.text for l in lines) + "\n"


def count_instructions(lines: List[MipsLine]) -> int:
    """THE shared group metric: instruction lines in the .text section only
    (no labels, directives, comments or blank lines)."""
    section, n = "text", 0
    for l in lines:
        k = l.kind
        if k == "directive":
            d = l.code.split()[0]
            if d in (".data", ".kdata"):
                section = "data"
            elif d in (".text", ".ktext"):
                section = "text"
        elif k == "instr" and section == "text":
            n += 1
    return n


def count_instructions_text(asm_text: str) -> int:
    return count_instructions(parse_asm(asm_text))
