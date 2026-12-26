"""
parser.py -- Part 1, owner: M2.  Hand-written recursive descent + precedence climbing.

PROPOSED GRAMMAR (freeze it Dec 13, then copy it into README.md):

  program   := { func_def | stmt }                 # top-level stmts = body of main
  func_def  := 'int' IDENT '(' [ 'int' IDENT { ',' 'int' IDENT } ] ')' block
  block     := '{' { stmt } '}'
  stmt      := 'int' IDENT [ '=' expr ] ';'                  -> VarDecl
             | 'int' IDENT '[' INT ']' ';'                   -> ArrayDecl
             | lvalue '=' expr ';'                           -> Assign
             | 'if' '(' cond ')' block [ 'else' block ]      -> If
             | 'while' '(' cond ')' block                    -> While
             | 'for' '(' [assign] ';' [cond] ';' [assign] ')' block -> For
             | 'return' expr ';'                             -> Return
             | 'print' '(' expr ')' ';'                      -> Print
             | IDENT '(' [ args ] ')' ';'                    -> ExprStmt(Call)
  lvalue    := IDENT | IDENT '[' expr ']'
  cond      := additive RELOP additive                      -> Compare
  expr      := additive [ RELOP additive ] [ '?' expr ':' expr ]
  additive  := term { ('+'|'-') term }
  term      := unary { '*' unary }
  unary     := [ '-' ] primary                              # -x == BinOp('-', Const 0, x)
  primary   := INT | IDENT | IDENT '[' expr ']' | IDENT '(' [args] ')' | '(' expr ')'

Notes
 * `x = (a > b) ? a : b;`  parses because '(' expr ')' may return a Compare node
   and the '?' follows.  Parser (or semantic.py) must reject a Compare used as a
   plain value, and a Ternary whose cond is not a Compare.
 * Every node gets line=token.line.   Syntax error -> ParseError(msg, line).
 * Do NOT fold or simplify anything here.  The AST must mirror the source
   (that is what makes the baseline and the optimizations measurable).
"""
from __future__ import annotations

from typing import List

from .ast_nodes import Program
from .errors import ParseError  # noqa: F401
from .lexer import Token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def parse_program(self) -> Program:
        raise NotImplementedError("TODO(M2): parser")
