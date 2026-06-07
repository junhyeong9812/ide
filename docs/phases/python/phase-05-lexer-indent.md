# python Phase 05 — 렉서 언어고유 (INDENT/DEDENT)

> **honest slice**: 들여쓰기 스택 알고리즘이 INDENT/DEDENT 를 실제로 발행한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_lexer_indent.py`**

```python
"""Phase 5 — Python 고유 렉싱(INDENT/DEDENT/NEWLINE/주석/묵시적 결합)의 honest slice.

honest slice: 들여쓰기 스택 알고리즘이 실제로 INDENT/DEDENT 를 발행한다.
"""

from ide.lexer.lexer import Lexer
from ide.lexer.token_types import TokenType

_LAYOUT = {TokenType.NEWLINE, TokenType.INDENT, TokenType.DEDENT}


def all_types(src: str) -> list[TokenType]:
    return [t.type for t in Lexer(src).tokenize() if not t.is_trivia()]


def test_indent_dedent_basic():
    src = "def f():\n    x\n"
    seq = all_types(src)
    # 기대: KEYWORD IDENT ( ) : NEWLINE INDENT IDENT NEWLINE DEDENT EOF
    assert seq == [
        TokenType.KEYWORD, TokenType.IDENTIFIER, TokenType.LPAREN, TokenType.RPAREN,
        TokenType.COLON, TokenType.NEWLINE,
        TokenType.INDENT, TokenType.IDENTIFIER, TokenType.NEWLINE,
        TokenType.DEDENT, TokenType.EOF,
    ]


def test_nested_indent_then_full_dedent():
    src = "if a:\n    if b:\n        c\n"
    seq = all_types(src)
    # 두 단계 INDENT 후, 끝에서 두 단계 DEDENT.
    assert seq.count(TokenType.INDENT) == 2
    assert seq.count(TokenType.DEDENT) == 2
    # 마지막 두 유의미 토큰은 DEDENT, EOF
    assert seq[-1] is TokenType.EOF
    assert seq[-2] is TokenType.DEDENT


def test_comment_is_trivia_and_no_indent_change():
    src = "x\n    # 주석만 있는 줄\ny\n"
    # 주석만 있는 줄은 INDENT 를 만들지 않는다.
    seq = all_types(src)
    assert TokenType.INDENT not in seq
    # 주석 토큰은 trivia 로 존재
    all_tokens = Lexer(src).tokenize()
    assert any(t.type is TokenType.COMMENT and t.is_trivia() for t in all_tokens)


def test_implicit_line_joining_in_brackets():
    # 괄호 안에서는 개행이 NEWLINE 을 만들지 않는다(묵시적 줄 연결).
    src = "f(\n    a,\n    b\n)"
    seq = all_types(src)
    assert TokenType.INDENT not in seq
    # 괄호가 닫히기 전까지 NEWLINE 없음 → NEWLINE 은 마지막 ')' 뒤(또는 EOF 직전)에만.
    assert seq.count(TokenType.NEWLINE) <= 1


def test_blank_lines_ignored():
    src = "a\n\n\nb\n"
    seq = all_types(src)
    assert TokenType.INDENT not in seq
    assert TokenType.DEDENT not in seq
```

## 2. Green — 구현 추가

`lexer.py` 는 Phase 4에서 최종본으로 작성했다(들여쓰기 처리 포함). 이 페이즈는 그 동작을 검증하는 테스트만 추가한다.

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
