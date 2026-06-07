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
