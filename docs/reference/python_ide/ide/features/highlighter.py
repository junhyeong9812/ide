"""구문 하이라이터. Java Highlighter 와 미러링.

렉서 단계만으로 충분히 빠르므로 타이핑 중 실시간 적용에 적합. 주석도 색칠하므로 버리지 않는다.
레이아웃 토큰(NEWLINE/INDENT/DEDENT)과 EOF 는 보이는 색이 없어 건너뛴다.
"""

from __future__ import annotations

from dataclasses import dataclass

from ide.lexer.lexer import Lexer
from ide.lexer.token_types import TokenType
from ide.source import Range, SourceText

_SKIP = {TokenType.EOF, TokenType.NEWLINE, TokenType.INDENT, TokenType.DEDENT}

_OPERATORS = {
    TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH,
    TokenType.DOUBLESLASH, TokenType.DOUBLESTAR, TokenType.PERCENT,
    TokenType.ASSIGN, TokenType.EQ, TokenType.NEQ,
    TokenType.LT, TokenType.GT, TokenType.LE, TokenType.GE, TokenType.ARROW,
}
_PUNCTUATION = {
    TokenType.LPAREN, TokenType.RPAREN, TokenType.LBRACKET, TokenType.RBRACKET,
    TokenType.LBRACE, TokenType.RBRACE, TokenType.COLON, TokenType.COMMA,
    TokenType.DOT, TokenType.SEMICOLON,
}


@dataclass(frozen=True)
class HighlightSpan:
    """하이라이트 한 조각: 소스 구간 + 스타일 이름."""

    range: Range
    style: str


class Highlighter:
    def highlight(self, source: str | SourceText) -> list[HighlightSpan]:
        src = source if isinstance(source, SourceText) else SourceText(source)
        spans: list[HighlightSpan] = []
        for t in Lexer(src).tokenize():
            if t.type in _SKIP:
                continue
            spans.append(HighlightSpan(t.range, self._style_for(t.type)))
        return spans

    @staticmethod
    def _style_for(type_: TokenType) -> str:
        if type_ is TokenType.KEYWORD:
            return "keyword"
        if type_ is TokenType.NUMBER:
            return "number"
        if type_ in (TokenType.STRING, TokenType.FSTRING):
            return "string"
        if type_ is TokenType.COMMENT:
            return "comment"
        if type_ is TokenType.IDENTIFIER:
            return "identifier"
        if type_ is TokenType.AT:
            return "decorator"
        if type_ in _OPERATORS:
            return "operator"
        if type_ in _PUNCTUATION:
            return "punctuation"
        if type_ is TokenType.ERROR:
            return "error"
        return "text"
