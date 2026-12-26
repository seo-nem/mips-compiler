"""
lexer.py -- Part 1, owner: M1.

Token kinds:  'INT' (number literal), 'IDENT', 'KW', 'OP', 'EOF'
Keywords:     int if else while for return print
Operators:    + - * ( ) [ ] { } ; , = ? :  < > <= >= == !=
Comments:     // to end of line
Rules:        * track line numbers (1-based) on every token
              * last token is always Token('EOF', '', last_line)
              * illegal character -> raise LexError("unexpected character 'x'", line)
Tip: one compiled `re` with named groups + re.finditer is ~25 lines.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .errors import LexError  # noqa: F401  (used by the real implementation)

KEYWORDS = {"int", "if", "else", "while", "for", "return", "print"}


@dataclass
class Token:
    kind: str
    value: str
    line: int


class Lexer:
    def __init__(self, source: str):
        self.source = source

    def tokenize(self) -> List[Token]:
        raise NotImplementedError("TODO(M1): lexer")
