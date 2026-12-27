"""
parser.py -- Part 1, owner: M2.  Hand-written recursive descent + precedence climbing.

GRAMMAR

  program   := { func_def | stmt }                 # top-level stmts = body of main
  func_def  := 'int' IDENT '(' [ 'int' IDENT { ',' 'int' IDENT } ] ')' block
  block     := '{' { stmt } '}'
  stmt      := 'int' IDENT [ '=' expr ] ';'                  -> VarDecl
             | 'int' IDENT '[' INT ']' ';'                   -> ArrayDecl
             | assign ';'                                    -> Assign
             | 'if' '(' cond ')' block [ 'else' block ]      -> If
             | 'while' '(' cond ')' block                    -> While
             | 'for' '(' [assign] ';' [cond] ';' [assign] ')' block -> For
             | 'return' expr ';'                             -> Return
             | 'print' '(' expr ')' ';'                      -> Print
             | IDENT '(' [ args ] ')' ';'                    -> ExprStmt(Call)
  assign    := lvalue '=' expr
  lvalue    := IDENT | IDENT '[' expr ']'
  args      := expr { ',' expr }
  cond      := additive RELOP additive                       -> Compare
  expr      := additive [ RELOP additive ] [ '?' expr ':' expr ]
  additive  := term { ('+'|'-') term }
  term      := unary { '*' unary }
  unary     := [ '-' ] primary                     # -x == BinOp('-', Const 0, x)
  primary   := INT | IDENT | IDENT '[' expr ']' | IDENT '(' [args] ')' | '(' expr ')'
  RELOP     := '<' | '>' | '<=' | '>=' | '==' | '!='

A Compare is only allowed as a condition.  Nothing is folded or simplified here.
"""
from __future__ import annotations

from typing import List

from .ast_nodes import (ArrayAccess, ArrayDecl, Assign, BinOp, Call, Compare, Const,
                        ExprStmt, For, FuncDef, If, Print, Program, Return, Ternary,
                        Var, VarDecl, While)
from .errors import ParseError
from .lexer import Token

RELOPS = ("<", ">", "<=", ">=", "==", "!=")


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    # ------------------------------------------------------------ token helpers
    def peek(self, offset: int = 0) -> Token:
        # never run past the final EOF token
        return self.tokens[min(self.pos + offset, len(self.tokens) - 1)]

    def advance(self) -> Token:
        tok = self.peek()
        self.pos += 1
        return tok

    def check(self, value: str, offset: int = 0) -> bool:
        """True if the token is this keyword or operator."""
        tok = self.peek(offset)
        return tok.kind in ("KW", "OP") and tok.value == value

    def match(self, value: str) -> bool:
        if self.check(value):
            self.advance()
            return True
        return False

    def error(self, expected: str) -> ParseError:
        tok = self.peek()
        found = "end of file" if tok.kind == "EOF" else f"'{tok.value}'"
        return ParseError(f"expected {expected}, found {found}", tok.line)

    def expect(self, value: str) -> Token:
        if not self.check(value):
            raise self.error(f"'{value}'")
        return self.advance()

    def expect_kind(self, kind: str, what: str) -> Token:
        if self.peek().kind != kind:
            raise self.error(what)
        return self.advance()

    # ------------------------------------------------------------------ program
    def parse_program(self) -> Program:
        functions, body = [], []
        while self.peek().kind != "EOF":
            # 'int' IDENT '(' starts a function; anything else is a statement
            if self.check("int") and self.peek(1).kind == "IDENT" and self.check("(", 2):
                functions.append(self.func_def())
            else:
                body.append(self.statement())
        return Program(functions, body, line=1)

    def func_def(self) -> FuncDef:
        line = self.expect("int").line
        name = self.expect_kind("IDENT", "a function name").value
        self.expect("(")
        params = []
        if not self.check(")"):
            while True:
                self.expect("int")
                params.append(self.expect_kind("IDENT", "a parameter name").value)
                if not self.match(","):
                    break
        self.expect(")")
        return FuncDef(name, params, self.block(), line=line)

    def block(self) -> list:
        self.expect("{")
        body = []
        while not self.check("}"):
            if self.peek().kind == "EOF":
                raise self.error("'}'")
            body.append(self.statement())
        self.expect("}")
        return body

    # --------------------------------------------------------------- statements
    def statement(self):
        tok = self.peek()
        if self.check("int"):
            return self.declaration()
        if self.check("if"):
            return self.if_stmt()
        if self.check("while"):
            return self.while_stmt()
        if self.check("for"):
            return self.for_stmt()
        if self.match("return"):
            value = self.value()
            self.expect(";")
            return Return(value, line=tok.line)
        if self.match("print"):
            self.expect("(")
            value = self.value()
            self.expect(")")
            self.expect(";")
            return Print(value, line=tok.line)
        if tok.kind == "IDENT":
            if self.check("(", 1):
                self.advance()
                call = self.call(tok)
                self.expect(";")
                return ExprStmt(call, line=tok.line)
            node = self.assignment()
            self.expect(";")
            return node
        raise self.error("a statement")

    def declaration(self):
        line = self.expect("int").line
        name = self.expect_kind("IDENT", "a variable name").value
        if self.match("["):
            size = int(self.expect_kind("INT", "an array size").value)
            self.expect("]")
            self.expect(";")
            return ArrayDecl(name, size, line=line)
        init = self.value() if self.match("=") else None
        self.expect(";")
        return VarDecl(name, init, line=line)

    def assignment(self) -> Assign:
        """lvalue '=' expr  (no ';', because 'for' uses it too)."""
        tok = self.expect_kind("IDENT", "a variable name")
        if self.match("["):
            index = self.value()
            self.expect("]")
            target = ArrayAccess(tok.value, index, line=tok.line)
        else:
            target = Var(tok.value, line=tok.line)
        self.expect("=")
        return Assign(target, self.value(), line=tok.line)

    def if_stmt(self) -> If:
        line = self.expect("if").line
        self.expect("(")
        cond = self.condition()
        self.expect(")")
        then_body = self.block()
        else_body = self.block() if self.match("else") else []
        return If(cond, then_body, else_body, line=line)

    def while_stmt(self) -> While:
        line = self.expect("while").line
        self.expect("(")
        cond = self.condition()
        self.expect(")")
        return While(cond, self.block(), line=line)

    def for_stmt(self) -> For:
        line = self.expect("for").line
        self.expect("(")
        init = None if self.check(";") else self.assignment()
        self.expect(";")
        cond = None if self.check(";") else self.condition()
        self.expect(";")
        step = None if self.check(")") else self.assignment()
        self.expect(")")
        return For(init, cond, step, self.block(), line=line)

    # -------------------------------------------------------------- expressions
    def condition(self) -> Compare:
        node = self.expression()
        if not isinstance(node, Compare):
            raise ParseError("condition must be a comparison", node.line)
        return node

    def value(self):
        """An expression used as a number (a comparison is not allowed)."""
        return self.require_value(self.expression())

    def require_value(self, node):
        if isinstance(node, Compare):
            raise ParseError("a comparison cannot be used as a value", node.line)
        return node

    def expression(self):
        node = self.additive()
        if self.peek().kind == "OP" and self.peek().value in RELOPS:
            op = self.advance()
            left = self.require_value(node)
            right = self.require_value(self.additive())
            node = Compare(op.value, left, right, line=op.line)
        if self.check("?"):
            question = self.advance()
            if not isinstance(node, Compare):
                raise ParseError("ternary condition must be a comparison", question.line)
            then_expr = self.value()
            self.expect(":")
            node = Ternary(node, then_expr, self.value(), line=question.line)
        return node

    def additive(self):
        node = self.term()
        while self.check("+") or self.check("-"):
            op = self.advance()
            left = self.require_value(node)
            right = self.require_value(self.term())
            node = BinOp(op.value, left, right, line=op.line)
        return node

    def term(self):
        node = self.unary()
        while self.check("*"):
            op = self.advance()
            left = self.require_value(node)
            right = self.require_value(self.unary())
            node = BinOp(op.value, left, right, line=op.line)
        return node

    def unary(self):
        if self.check("-"):
            op = self.advance()
            operand = self.require_value(self.primary())
            return BinOp("-", Const(0, line=op.line), operand, line=op.line)
        return self.primary()

    def primary(self):
        tok = self.peek()
        if tok.kind == "INT":
            self.advance()
            return Const(int(tok.value), line=tok.line)
        if tok.kind == "IDENT":
            self.advance()
            if self.check("("):
                return self.call(tok)
            if self.match("["):
                index = self.value()
                self.expect("]")
                return ArrayAccess(tok.value, index, line=tok.line)
            return Var(tok.value, line=tok.line)
        if self.match("("):
            node = self.expression()  # may be a Compare: (a > b) ? a : b
            self.expect(")")
            return node
        raise self.error("an expression")

    def call(self, name: Token) -> Call:
        self.expect("(")
        args = []
        if not self.check(")"):
            args.append(self.value())
            while self.match(","):
                args.append(self.value())
        self.expect(")")
        return Call(name.value, args, line=name.line)
