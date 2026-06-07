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
