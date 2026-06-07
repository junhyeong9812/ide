# python Phase 03 — 토큰

> **honest slice**: Token 생성·동등성·trivia 구분·키워드 분류 + NEWLINE/INDENT/DEDENT 타입 존재.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_token.py`**

```python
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
```

## 2. Green — 구현 추가

**`ide/lexer/__init__.py`**

```python
"""렉서 패키지: 소스 문자열 -> 토큰 스트림."""
```

**`ide/lexer/token_types.py`**

```python
"""토큰 종류(TokenType) + 키워드 분류. Java 의 TokenType enum 과 미러링.

Python 고유: 들여쓰기가 문법이므로 NEWLINE/INDENT/DEDENT 토큰이 추가된다.
"""

from __future__ import annotations

from enum import Enum, auto


class TokenType(Enum):
    # 단어류
    IDENTIFIER = auto()
    KEYWORD = auto()

    # 리터럴
    NUMBER = auto()
    STRING = auto()
    FSTRING = auto()  # f"..." (내부 {expr} 중첩 렉싱은 Phase 5 메모)

    # 연산자
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    DOUBLESLASH = auto()  # //
    DOUBLESTAR = auto()   # **
    PERCENT = auto()
    ASSIGN = auto()       # =
    EQ = auto()           # ==
    NEQ = auto()          # !=
    LT = auto()
    GT = auto()
    LE = auto()
    GE = auto()
    ARROW = auto()        # ->

    # 구분자
    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()
    COLON = auto()
    COMMA = auto()
    DOT = auto()
    SEMICOLON = auto()
    AT = auto()           # 데코레이터 @

    # Python 고유 구조 토큰
    NEWLINE = auto()      # 논리적 줄 끝(문장 종결자)
    INDENT = auto()       # 들여쓰기 증가
    DEDENT = auto()       # 들여쓰기 감소

    # 트리비아/특수
    COMMENT = auto()      # # ... (파서는 무시, 하이라이터는 사용)
    EOF = auto()
    ERROR = auto()


# Python 키워드(toy subset + README 목록)
_KEYWORDS = frozenset({
    "def", "class", "if", "else", "elif", "for", "while", "return",
    "import", "from", "try", "except", "finally", "with", "as",
    "yield", "lambda", "pass", "break", "continue",
    "and", "or", "not", "in", "is", "global", "nonlocal",
    "True", "False", "None",
})


def classify_word(word: str) -> TokenType:
    """식별자처럼 생긴 단어가 키워드면 KEYWORD, 아니면 IDENTIFIER."""
    return TokenType.KEYWORD if word in _KEYWORDS else TokenType.IDENTIFIER
```

**`ide/lexer/token.py`**

```python
"""Token: 종류 + 원문(lexeme) + 위치. Java 의 Token record 와 미러링."""

from __future__ import annotations

from dataclasses import dataclass

from ide.lexer.token_types import TokenType
from ide.source import Range


@dataclass(frozen=True)
class Token:
    """하나의 토큰.

    공개 계약(동결): type + text + range. range 덕분에 토큰이 소스의 어느 구간인지 알 수 있다.
    트리비아: 주석은 토큰으로 만들되 is_trivia() 로 표시(파서는 건너뛰고 하이라이터는 색칠).
    """

    type: TokenType
    text: str
    range: Range

    def is_trivia(self) -> bool:
        return self.type is TokenType.COMMENT

    def is_(self, t: TokenType) -> bool:
        return self.type is t

    def __str__(self) -> str:
        return self.type.name + ("" if not self.text else f":{self.text}")
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
