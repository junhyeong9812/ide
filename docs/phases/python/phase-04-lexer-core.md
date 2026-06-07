# python Phase 04 — 렉서 코어

> **honest slice**: 대표 스니펫 `x = 10 + y` 가 실제 토큰 스트림으로 변환된다.

> 참고: 아래 `lexer.py` 는 Phase 5(INDENT/DEDENT/주석/묵시적 결합)까지 포함한 **최종본**이다. 지금 전부 작성해도 Phase 4 테스트(레이아웃 토큰 제외 비교)는 통과한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_lexer.py`**

```python
"""Phase 4 — 렉서 코어의 honest slice 검증.

honest slice: 대표 스니펫이 실제 토큰 스트림으로 변환된다(들여쓰기/주석은 Phase 5).

주의: Python 은 레이아웃 토큰(NEWLINE/INDENT/DEDENT)이 있는 언어다. Phase 5에서 그 토큰이
추가되어도 이 테스트가 계속 green 이도록, '유의미 토큰'(트리비아·레이아웃 제외)만 비교한다.
이것이 올바른 공개 계약이다(렉서 코어가 식별자/숫자/연산자를 옳게 끊는다).
"""

from ide.lexer.lexer import Lexer
from ide.lexer.token import Token
from ide.lexer.token_types import TokenType

_LAYOUT = {TokenType.NEWLINE, TokenType.INDENT, TokenType.DEDENT}


def significant(src: str) -> list[Token]:
    return [t for t in Lexer(src).tokenize() if not t.is_trivia() and t.type not in _LAYOUT]


def types(src: str) -> list[TokenType]:
    return [t.type for t in significant(src)]


def test_tokenizes_assignment():
    toks = significant("x = 10 + y")
    assert [t.type for t in toks[:5]] == [
        TokenType.IDENTIFIER, TokenType.ASSIGN, TokenType.NUMBER,
        TokenType.PLUS, TokenType.IDENTIFIER,
    ]
    assert toks[0].text == "x"
    assert toks[2].text == "10"
    assert toks[-1].type is TokenType.EOF


def test_tokenizes_string():
    toks = significant('"hello"')
    assert toks[0].type is TokenType.STRING
    assert toks[0].text == '"hello"'


def test_recognizes_two_char_operators():
    assert types("a == b") == [
        TokenType.IDENTIFIER, TokenType.EQ, TokenType.IDENTIFIER, TokenType.EOF
    ]


def test_python_operators():
    # // ** -> 는 Python 고유 연산자
    assert types("a // b ** c") == [
        TokenType.IDENTIFIER, TokenType.DOUBLESLASH, TokenType.IDENTIFIER,
        TokenType.DOUBLESTAR, TokenType.IDENTIFIER, TokenType.EOF
    ]


def test_keyword_vs_identifier():
    toks = significant("def greet")
    assert toks[0].type is TokenType.KEYWORD
    assert toks[1].type is TokenType.IDENTIFIER


def test_empty_source_is_just_eof():
    # 경계값: 빈 소스는 EOF 하나만.
    tokens = Lexer("").tokenize()
    assert len(tokens) == 1
    assert tokens[0].type is TokenType.EOF


def test_token_range_is_correct():
    # future pressure test: 토큰 range 가 정확한 구간을 가리킨다.
    num = significant("ab 42")[1]  # NUMBER(42), offset 3..5
    assert num.range.start.offset == 3
    assert num.range.end.offset == 5
```

## 2. Green — 구현 추가

**`ide/lexer/lexer.py`**

```python
"""렉서: 소스 문자열 -> 토큰 리스트. Java 의 Lexer 와 미러링.

Phase 4(코어): 식별자/키워드, 숫자, 문자열, 연산자/구분자, EOF.
Phase 5(언어 고유): NEWLINE/INDENT/DEDENT 들여쓰기 처리 + 주석 # + 괄호 내 묵시적 줄 연결.

들여쓰기 스택 알고리즘(README Phase 1):
  1. indent_stack = [0] 으로 시작
  2. 논리적 줄 시작에서 선행 공백 폭을 잰다
  3. top 보다 크면 INDENT 발행 + push
  4. top 보다 작으면 같아질 때까지 pop, 각각 DEDENT 발행
  5. 괄호( ( [ { ) 안에서는 개행을 무시한다(묵시적 줄 연결)
"""

from __future__ import annotations

from ide.lexer.token import Token
from ide.lexer.token_types import TokenType, classify_word
from ide.source import Position, Range, SourceText

_OPEN = {TokenType.LPAREN, TokenType.LBRACKET, TokenType.LBRACE}
_CLOSE = {TokenType.RPAREN, TokenType.RBRACKET, TokenType.RBRACE}


class Lexer:
    def __init__(self, source: str | SourceText) -> None:
        self._source = source if isinstance(source, SourceText) else SourceText(source)
        self._s = self._source.content
        self._pos = 0

    def tokenize(self) -> list[Token]:
        """레이아웃(NEWLINE/INDENT/DEDENT)을 포함한 토큰 스트림을 만든다."""
        self._pos = 0
        tokens: list[Token] = []
        indent_stack = [0]
        bracket_depth = 0
        at_line_start = True
        line_has_content = False

        while True:
            if at_line_start and bracket_depth == 0:
                consumed = self._handle_line_start(tokens, indent_stack)
                if self._at_end():
                    break
                if consumed:  # 빈 줄/주석만 있는 줄 → 들여쓰기 변화 없음
                    continue
                at_line_start = False
                line_has_content = False

            self._skip_inline()
            if self._at_end():
                break

            c = self._peek()
            if c == "#":
                tokens.append(self._scan_comment())  # 트리비아
                continue
            if c == "\n":
                nl_start = self._pos
                self._advance()
                if bracket_depth == 0:
                    if line_has_content:
                        tokens.append(self._make(TokenType.NEWLINE, nl_start, self._pos, "\n"))
                        line_has_content = False
                    at_line_start = True
                # 괄호 안이면 개행 무시(묵시적 줄 연결)
                continue

            tok = self._scan_token()
            tokens.append(tok)
            line_has_content = True
            if tok.type in _OPEN:
                bracket_depth += 1
            elif tok.type in _CLOSE:
                bracket_depth = max(0, bracket_depth - 1)

        # 파일 끝 처리: 마지막 줄에 내용이 있으면 NEWLINE, 남은 들여쓰기를 DEDENT 로 닫고 EOF.
        if line_has_content:
            tokens.append(self._make(TokenType.NEWLINE, self._pos, self._pos, ""))
        while len(indent_stack) > 1:
            indent_stack.pop()
            tokens.append(self._zero(TokenType.DEDENT))
        tokens.append(self._make(TokenType.EOF, self._pos, self._pos, ""))
        return tokens

    # --- 줄 시작(들여쓰기) 처리 ----------------------------------------------

    def _handle_line_start(self, tokens: list[Token], indent_stack: list[int]) -> bool:
        """논리적 줄 시작에서 들여쓰기를 측정해 INDENT/DEDENT 발행.

        반환값 consumed: 빈 줄/주석만 있는 줄을 통째로 소비했으면 True(들여쓰기 변화 없음).
        """
        width = 0
        while not self._at_end() and self._peek() in (" ", "\t"):
            # NOTE(tab): 실제 Python 은 탭을 다음 8칸 경계로 정렬한다. 학습용으로는 1칸 취급.
            width += 1
            self._pos += 1

        # 빈 줄
        if self._at_end() or self._peek() == "\n":
            if not self._at_end():
                self._advance()  # 개행 소비
            return True
        # 주석만 있는 줄
        if self._peek() == "#":
            tokens.append(self._scan_comment())
            if not self._at_end() and self._peek() == "\n":
                self._advance()
            return True

        # 내용이 있는 줄 → 들여쓰기 비교
        top = indent_stack[-1]
        if width > top:
            indent_stack.append(width)
            tokens.append(self._zero(TokenType.INDENT))
        elif width < top:
            while len(indent_stack) > 1 and indent_stack[-1] > width:
                indent_stack.pop()
                tokens.append(self._zero(TokenType.DEDENT))
            # NOTE(phase-10): width 가 스택의 어떤 레벨과도 맞지 않으면 IndentationError 진단.
        return False

    def _scan_comment(self) -> Token:
        start = self._pos
        while not self._at_end() and self._peek() != "\n":
            self._pos += 1
        return self._make(TokenType.COMMENT, start, self._pos, self._s[start:self._pos])

    def _scan_token(self) -> Token:
        start = self._pos
        c = self._peek()
        if self._is_ident_start(c):
            return self._scan_word(start)
        if c.isdigit():
            return self._scan_number(start)
        if c in ('"', "'"):
            return self._scan_string(start)
        return self._scan_operator(start)

    # --- 스캐너 ---------------------------------------------------------------

    def _scan_word(self, start: int) -> Token:
        while not self._at_end() and self._is_ident_part(self._peek()):
            self._pos += 1
        text = self._s[start:self._pos]
        return self._make(classify_word(text), start, self._pos, text)

    def _scan_number(self, start: int) -> Token:
        # honest slice: 10, 3.14, 100_000 형태. (진법/허수 j 등은 주석 범위.)
        while not self._at_end() and (self._peek().isdigit() or self._peek() in ("_", ".")):
            self._pos += 1
        return self._make(TokenType.NUMBER, start, self._pos, self._s[start:self._pos])

    def _scan_string(self, start: int) -> Token:
        quote = self._s[self._pos]
        self._pos += 1  # 여는 따옴표
        while not self._at_end() and self._peek() != quote and self._peek() != "\n":
            if self._peek() == "\\" and self._pos + 1 < len(self._s):
                self._pos += 1
            self._pos += 1
        if not self._at_end() and self._peek() == quote:
            self._pos += 1
        # NOTE(phase-5+): f"..." 내부 {expr} 중첩 렉싱, 여러 줄 """...""" 는 확장 포인트.
        return self._make(TokenType.STRING, start, self._pos, self._s[start:self._pos])

    def _scan_operator(self, start: int) -> Token:
        c = self._advance()
        simple = {
            "+": TokenType.PLUS, "-": TokenType.MINUS, "%": TokenType.PERCENT,
            "(": TokenType.LPAREN, ")": TokenType.RPAREN,
            "[": TokenType.LBRACKET, "]": TokenType.RBRACKET,
            "{": TokenType.LBRACE, "}": TokenType.RBRACE,
            ":": TokenType.COLON, ",": TokenType.COMMA, ".": TokenType.DOT,
            ";": TokenType.SEMICOLON, "@": TokenType.AT,
        }
        if c in simple:
            if c == "-" and self._match(">"):
                return self._make(TokenType.ARROW, start, self._pos, self._s[start:self._pos])
            return self._make(simple[c], start)
        if c == "*":
            return self._two_or_one(start, "*", TokenType.DOUBLESTAR, TokenType.STAR)
        if c == "/":
            return self._two_or_one(start, "/", TokenType.DOUBLESLASH, TokenType.SLASH)
        if c == "=":
            return self._two_or_one(start, "=", TokenType.EQ, TokenType.ASSIGN)
        if c == "!":
            if self._match("="):
                return self._make(TokenType.NEQ, start, self._pos, self._s[start:self._pos])
            return self._make(TokenType.ERROR, start, self._pos, self._s[start:self._pos])
        if c == "<":
            return self._two_or_one(start, "=", TokenType.LE, TokenType.LT)
        if c == ">":
            return self._two_or_one(start, "=", TokenType.GE, TokenType.GT)
        return self._make(TokenType.ERROR, start, self._pos, self._s[start:self._pos])

    def _two_or_one(self, start: int, expect: str, two: TokenType, one: TokenType) -> Token:
        if self._match(expect):
            return self._make(two, start, self._pos, self._s[start:self._pos])
        return self._make(one, start)

    # --- 저수준 유틸 ----------------------------------------------------------

    def _skip_inline(self) -> None:
        # 개행을 제외한 인라인 공백(스페이스/탭)만 건너뛴다. 개행은 의미가 있으므로 남긴다.
        while not self._at_end() and self._peek() in (" ", "\t"):
            self._pos += 1

    @staticmethod
    def _is_ident_start(c: str) -> bool:
        return c.isalpha() or c == "_"

    @staticmethod
    def _is_ident_part(c: str) -> bool:
        return c.isalnum() or c == "_"

    def _peek(self) -> str:
        return self._s[self._pos]

    def _advance(self) -> str:
        ch = self._s[self._pos]
        self._pos += 1
        return ch

    def _match(self, expect: str) -> bool:
        if not self._at_end() and self._peek() == expect:
            self._pos += 1
            return True
        return False

    def _at_end(self) -> bool:
        return self._pos >= len(self._s)

    def _zero(self, type_: TokenType) -> Token:
        """현재 위치의 길이 0 토큰(INDENT/DEDENT 용)."""
        return self._make(type_, self._pos, self._pos, "")

    def _make(self, type_: TokenType, start: int, end: int | None = None, text: str | None = None) -> Token:
        if end is None:  # 길이 1 토큰
            end = start + 1
            text = self._s[start:end]
        from_ = self._source.position_at(start)
        to = self._source.position_at(end)
        return Token(type_, text if text is not None else "", Range(from_, to))
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
