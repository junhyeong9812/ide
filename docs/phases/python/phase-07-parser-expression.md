# python Phase 07 — 파서 표현식 (Pratt)

> **honest slice**: `1 + 2 * 3` 이 `(+ 1 (* 2 3))` 로 파싱된다. (논리 and/or 는 키워드)

> 참고: 아래 `parser.py` 는 Phase 8(문장/선언 + 에러복구)까지 포함한 **최종본**이다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_parser_expression.py`**

```python
"""Phase 7 — 표현식 파서(Pratt 우선순위)의 honest slice 검증. Java 와 미러링.

honest slice: 연산자 우선순위/결합이 실제 트리 모양으로 반영된다.
Python 차이: 논리 연산자가 and/or 키워드다.
"""

from ide.parser.ast_printer import to_sexpr
from ide.parser.parser import Parser


def parse(src: str) -> str:
    return to_sexpr(Parser(src).parse_expression())


def test_multiplication_binds_tighter():
    assert parse("1 + 2 * 3") == "(+ 1 (* 2 3))"


def test_left_associativity():
    assert parse("1 * 2 + 3") == "(+ (* 1 2) 3)"


def test_comparison_and_logical():
    # == 가 and 보다 단단히 묶인다.
    assert parse("a == b and c") == "(and (== a b) c)"


def test_grouping_overrides_precedence():
    assert parse("(1 + 2) * 3") == "(* (+ 1 2) 3)"


def test_unary_call_member():
    assert parse("-x") == "(- x)"
    assert parse("obj.f(1)") == "(call (. obj f) 1)"
```

## 2. Green — 구현 추가

**`ide/parser/precedence.py`**

```python
"""이항 연산자 우선순위. Java Precedence 와 미러링.

Python 차이: 논리 연산자 and/or 가 키워드이므로, 토큰 타입뿐 아니라 텍스트도 본다.
숫자가 클수록 더 단단히 묶인다.
"""

from __future__ import annotations

from ide.lexer.token import Token
from ide.lexer.token_types import TokenType

NONE = 0

# 토큰 타입 기반(산술/비교)
_BY_TYPE: dict[TokenType, int] = {
    TokenType.EQ: 3, TokenType.NEQ: 3,
    TokenType.LT: 4, TokenType.GT: 4, TokenType.LE: 4, TokenType.GE: 4,
    TokenType.PLUS: 5, TokenType.MINUS: 5,
    TokenType.STAR: 6, TokenType.SLASH: 6, TokenType.DOUBLESLASH: 6,
    TokenType.PERCENT: 6, TokenType.DOUBLESTAR: 7,
}

# 키워드 기반(논리)
_BY_KEYWORD: dict[str, int] = {"or": 1, "and": 2}


def binary_precedence(token: Token) -> int:
    """이항 연산자면 우선순위, 아니면 NONE(0)."""
    if token.type is TokenType.KEYWORD:
        return _BY_KEYWORD.get(token.text, NONE)
    return _BY_TYPE.get(token.type, NONE)


def is_binary_operator(token: Token) -> bool:
    return binary_precedence(token) != NONE
```

**`ide/parser/parser.py`**

```python
"""재귀 하강 + Pratt 파서. Java Parser 와 미러링.

Phase 7: 표현식. Phase 8: 문장/선언 + 에러 복구.

입력 토큰에서 트리비아(주석)만 제거한다. 레이아웃 토큰(NEWLINE/INDENT/DEDENT)은
문장 파싱(Phase 8)에 필요하므로 남긴다. 표현식 파서는 비-연산자 토큰(NEWLINE 등)에서 멈춘다.
"""

from __future__ import annotations

from ide.diagnostic import DiagnosticCollector
from ide.lexer.lexer import Lexer
from ide.lexer.token import Token
from ide.lexer.token_types import TokenType
from ide.parser import ast_nodes as ast
from ide.parser import precedence
from ide.source import Range, SourceText


class Parser:
    def __init__(self, source: str | SourceText) -> None:
        src = source if isinstance(source, SourceText) else SourceText(source)
        self._tokens = [t for t in Lexer(src).tokenize() if not t.is_trivia()]
        self._pos = 0
        self._diagnostics = DiagnosticCollector()

    @property
    def diagnostics(self) -> DiagnosticCollector:
        return self._diagnostics

    # === 표현식 (Phase 7) ====================================================

    def parse_expression(self) -> ast.Expression:
        return self._expression()

    def _expression(self) -> ast.Expression:
        return self._parse_precedence(1)

    def _parse_precedence(self, min_prec: int) -> ast.Expression:
        left = self._unary()
        while not self._at_end():
            tok = self._peek()
            if not precedence.is_binary_operator(tok):
                break
            prec = precedence.binary_precedence(tok)
            if prec < min_prec:
                break
            op = self._advance()
            right = self._parse_precedence(prec + 1)  # 좌결합
            left = ast.Binary(self._span(left.range, right.range), left, op.text, right)
        return left

    def _unary(self) -> ast.Expression:
        # 전위 단항: -x, not x
        if self._check(TokenType.MINUS) or self._check_keyword("not"):
            op = self._advance()
            operand = self._unary()
            return ast.Unary(self._span(op.range, operand.range), op.text, operand)
        return self._postfix()

    def _postfix(self) -> ast.Expression:
        expr = self._primary()
        while True:
            if self._check(TokenType.DOT):
                self._advance()
                name = self._expect(TokenType.IDENTIFIER)
                expr = ast.Member(self._span(expr.range, name.range), expr, name.text)
            elif self._check(TokenType.LPAREN):
                self._advance()
                args = self._arguments()
                close = self._expect(TokenType.RPAREN)
                expr = ast.Call(self._span(expr.range, close.range), expr, args)
            else:
                return expr

    def _arguments(self) -> list[ast.Expression]:
        args: list[ast.Expression] = []
        if not self._check(TokenType.RPAREN):
            while True:
                args.append(self._expression())
                if not self._match(TokenType.COMMA):
                    break
        return args

    def _primary(self) -> ast.Expression:
        t = self._peek()
        if t.type is TokenType.NUMBER:
            self._advance()
            return ast.Literal(t.range, ast.LiteralKind.NUMBER, t.text)
        if t.type is TokenType.STRING:
            self._advance()
            return ast.Literal(t.range, ast.LiteralKind.STRING, t.text)
        if t.type is TokenType.IDENTIFIER:
            self._advance()
            return ast.Identifier(t.range, t.text)
        if t.type is TokenType.KEYWORD:
            self._advance()
            if t.text in ("True", "False"):
                return ast.Literal(t.range, ast.LiteralKind.BOOL, t.text)
            if t.text == "None":
                return ast.Literal(t.range, ast.LiteralKind.NONE, t.text)
            return ast.Identifier(t.range, t.text)
        if t.type is TokenType.LPAREN:
            self._advance()
            inner = self._expression()
            self._expect(TokenType.RPAREN)
            return inner  # 그룹은 우선순위만 바꾸므로 안쪽을 그대로 반환
        # 에러 복구: 표현식이 와야 할 자리에 다른 토큰.
        self._error(t, "표현식이 필요합니다", "E_EXPR")
        return ast.ErrorExpr(t.range)

    # === 문장/선언 (Phase 8) =================================================

    def parse_program(self) -> list[ast.Statement]:
        """최상위 = 문장들의 나열(Python 은 모듈 레벨이 곧 문장 나열)."""
        stmts: list[ast.Statement] = []
        while not self._at_end():
            if self._check(TokenType.NEWLINE):
                self._advance()  # 떠도는 NEWLINE 허용
                continue
            before = self._pos
            stmts.append(self._statement())
            if self._pos == before:
                self._advance()
        return stmts

    # 별칭(테스트/세션에서 사용)
    parse_statements = parse_program

    def _statement(self) -> ast.Statement:
        t = self._peek()
        if t.type is TokenType.KEYWORD:
            kw = t.text
            if kw == "if":
                return self._if_stmt()
            if kw == "while":
                return self._while_stmt()
            if kw == "def":
                return self._func_def()
            if kw == "class":
                return self._class_def()
            if kw == "return":
                return self._return_stmt()
            # True/False/None/not 등은 표현식 문장으로
            return self._expr_stmt()
        if t.type is TokenType.IDENTIFIER:
            if self._peek_at(1).type is TokenType.ASSIGN:
                return self._assign()
            return self._expr_stmt()
        return self._error_recover("문장을 시작할 수 없는 토큰: " + str(t))

    def _suite(self) -> list[ast.Statement]:
        """들여쓰기 블록: NEWLINE INDENT 문장들 DEDENT."""
        self._expect(TokenType.NEWLINE)
        self._expect(TokenType.INDENT)
        stmts: list[ast.Statement] = []
        while not self._check(TokenType.DEDENT) and not self._at_end():
            if self._check(TokenType.NEWLINE):
                self._advance()
                continue
            before = self._pos
            stmts.append(self._statement())
            if self._pos == before:
                self._advance()
        self._expect(TokenType.DEDENT)
        return stmts

    def _if_stmt(self) -> ast.Statement:
        kw = self._advance()  # if
        cond = self._expression()
        self._expect(TokenType.COLON)
        then_body = self._suite()
        else_body = None
        if self._check_keyword("else"):
            self._advance()
            self._expect(TokenType.COLON)
            else_body = self._suite()
        end = (else_body or then_body)[-1].range if (else_body or then_body) else kw.range
        return ast.If(self._span(kw.range, end), cond, then_body, else_body)

    def _while_stmt(self) -> ast.Statement:
        kw = self._advance()  # while
        cond = self._expression()
        self._expect(TokenType.COLON)
        body = self._suite()
        end = body[-1].range if body else kw.range
        return ast.While(self._span(kw.range, end), cond, body)

    def _func_def(self) -> ast.Statement:
        kw = self._advance()  # def
        name = self._expect(TokenType.IDENTIFIER)
        self._expect(TokenType.LPAREN)
        params = self._param_names()
        self._expect(TokenType.RPAREN)
        self._expect(TokenType.COLON)
        body = self._suite()
        end = body[-1].range if body else name.range
        return ast.FunctionDef(self._span(kw.range, end), name.text, params, body)

    def _param_names(self) -> list[str]:
        names: list[str] = []
        if not self._check(TokenType.RPAREN):
            while True:
                names.append(self._expect(TokenType.IDENTIFIER).text)
                if not self._match(TokenType.COMMA):
                    break
        return names

    def _class_def(self) -> ast.Statement:
        kw = self._advance()  # class
        name = self._expect(TokenType.IDENTIFIER)
        self._expect(TokenType.COLON)
        body = self._suite()
        end = body[-1].range if body else name.range
        return ast.ClassDef(self._span(kw.range, end), name.text, body)

    def _return_stmt(self) -> ast.Statement:
        kw = self._advance()  # return
        value = None if self._check(TokenType.NEWLINE) else self._expression()
        self._expect(TokenType.NEWLINE)
        end = value.range if value is not None else kw.range
        return ast.Return(self._span(kw.range, end), value)

    def _assign(self) -> ast.Statement:
        name = self._advance()  # IDENTIFIER
        self._advance()  # '='
        value = self._expression()
        self._expect(TokenType.NEWLINE)
        return ast.Assign(self._span(name.range, value.range), name.text, value)

    def _expr_stmt(self) -> ast.Statement:
        expr = self._expression()
        self._expect(TokenType.NEWLINE)
        return ast.ExpressionStmt(self._span(expr.range, expr.range), expr)

    def _error_recover(self, message: str) -> ast.Statement:
        """에러 복구: 진단 후 동기화. Python 정책 = 다음 NEWLINE 또는 DEDENT 까지."""
        at = self._peek()
        self._error(at, message, "E_PARSE")
        self._synchronize()
        return ast.ErrorStmt(at.range)

    def _synchronize(self) -> None:
        while not self._at_end():
            t = self._peek().type
            if t is TokenType.NEWLINE:
                self._advance()
                return
            if t is TokenType.DEDENT:
                return
            self._advance()

    # === 토큰 커서 유틸 ======================================================

    def _peek(self) -> Token:
        return self._tokens[self._pos]

    def _peek_at(self, offset: int) -> Token:
        i = min(self._pos + offset, len(self._tokens) - 1)
        return self._tokens[i]

    def _advance(self) -> Token:
        t = self._tokens[self._pos]
        if self._pos < len(self._tokens) - 1:
            self._pos += 1
        return t

    def _check(self, type_: TokenType) -> bool:
        return self._peek().type is type_

    def _check_keyword(self, kw: str) -> bool:
        return self._check(TokenType.KEYWORD) and self._peek().text == kw

    def _match(self, type_: TokenType) -> bool:
        if self._check(type_):
            self._advance()
            return True
        return False

    def _at_end(self) -> bool:
        return self._peek().type is TokenType.EOF

    def _expect(self, type_: TokenType) -> Token:
        if self._check(type_):
            return self._advance()
        self._error(self._peek(), f"기대한 토큰 {type_.name} 대신 {self._peek()} 발견", "E_EXPECT")
        return self._peek()

    def _error(self, at: Token, message: str, code: str) -> None:
        from ide.diagnostic import Diagnostic, Severity
        self._diagnostics.report(Diagnostic(Severity.ERROR, message, at.range, code))

    @staticmethod
    def _span(a: Range, b: Range) -> Range:
        return Range(a.start, b.end)
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
