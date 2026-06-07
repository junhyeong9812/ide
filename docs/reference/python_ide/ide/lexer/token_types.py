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
