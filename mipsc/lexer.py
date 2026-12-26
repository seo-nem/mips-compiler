from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List

from .errors import LexError

KEYWORDS = frozenset({"int", "if", "else", "while", "for", "return", "print"})
MAX_INT = (1 << 31) - 1  # Largest positive signed 32-bit integer (2147483647)


@dataclass
class Token:
    kind: str   # 'INT' | 'IDENT' | 'KW' | 'OP' | 'EOF'
    value: str  # Exact source lexeme
    line: int   # 1-based source line number


# Order matters: earlier alternatives take priority over later ones.
# Lone '/' is intentionally unsupported (no division operator in the spec).
_TOKEN_SPEC = (
    ("COMMENT",  r"//[^\n]*"),
    ("NEWLINE",  r"\n"),
    ("SKIP",     r"[ \t\r]+"),
    ("BADNUM",   r"\d+[A-Za-z_][A-Za-z0-9_]*"),
    ("INT",      r"\d+"),
    ("IDENT",    r"[A-Za-z_][A-Za-z0-9_]*"),
    ("OP",       r"<=|>=|==|!=|[+\-*<>=(){}\[\];,?:]"),
    ("MISMATCH", r"."),
)

_MASTER_RE = re.compile(
    "|".join(f"(?P<{name}>{pattern})" for name, pattern in _TOKEN_SPEC)
)


class Lexer:
    """Converts source text into a list of tokens ending with EOF."""

    def __init__(self, source: str) -> None:
        self.source = source

    def tokenize(self) -> List[Token]:
        """Return all tokens including a trailing EOF token.

        Raises LexError(message, line) on illegal characters, malformed
        numbers, or integer literals exceeding 32-bit signed max.
        """
        tokens: List[Token] = []
        line = 1

        for match in _MASTER_RE.finditer(self.source):
            kind = match.lastgroup
            text = match.group()

            if kind == "NEWLINE":
                line += 1
            elif kind in ("SKIP", "COMMENT"):
                continue
            elif kind == "BADNUM":
                raise LexError(f"invalid number '{text}'", line)
            elif kind == "MISMATCH":
                raise LexError(f"unexpected character {text!r}", line)
            elif kind == "INT":
                if int(text) > MAX_INT:
                    raise LexError(
                        f"integer literal {text} is too large for 32 bits", line
                    )
                tokens.append(Token("INT", text, line))
            elif kind == "IDENT":
                tok_kind = "KW" if text in KEYWORDS else "IDENT"
                tokens.append(Token(tok_kind, text, line))
            else:  # kind == "OP"
                tokens.append(Token("OP", text, line))

        tokens.append(Token("EOF", "", line))
        return tokens