"""Phase 3 — 토큰 자료형의 honest slice 검증.

honest slice: Token 을 만들고, 동등성/trivia 구분/키워드 분류가 실제로 동작한다.
"""

from ide.lexer.token import Token
from ide.lexer.token_types import TokenType, classify_word
from ide.source import Position, Range


def r() -> Range:
    return Range(Position(1, 1, 0), Position(1, 2, 1))


def test_token_equality():
    a = Token(TokenType.IDENTIFIER, "x", r())
    b = Token(TokenType.IDENTIFIER, "x", r())
    assert a == b  # dataclass 값 동등성


def test_comment_is_trivia():
    comment = Token(TokenType.COMMENT, "# hi", r())
    ident = Token(TokenType.IDENTIFIER, "x", r())
    assert comment.is_trivia()
    assert not ident.is_trivia()


def test_keyword_classification():
    assert classify_word("def") is TokenType.KEYWORD
    assert classify_word("my_var") is TokenType.IDENTIFIER


def test_python_specific_token_types_exist():
    # Python 고유: 들여쓰기 문법용 토큰 타입이 존재한다.
    for name in ("NEWLINE", "INDENT", "DEDENT"):
        assert hasattr(TokenType, name)
