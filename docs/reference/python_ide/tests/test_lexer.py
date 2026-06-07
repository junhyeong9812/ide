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
