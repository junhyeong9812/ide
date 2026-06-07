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
