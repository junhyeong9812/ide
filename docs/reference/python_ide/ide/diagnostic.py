"""진단 모델: Severity / Diagnostic / DiagnosticCollector. Java 와 1:1 미러링."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ide.source import Range


class Severity(Enum):
    """진단 심각도. 에디터가 빨강/노랑/파랑으로 구분 표시한다."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass(frozen=True)
class Diagnostic:
    """하나의 문제 보고. 렉서/파서/의미분석 어디서든 같은 모양으로 만든다.

    공개 계약(동결): severity + message + range(어디서) + code(분류 키, None 허용).
    """

    severity: Severity
    message: str
    range: Range
    code: str | None = None

    def __str__(self) -> str:
        tail = f" [{self.code}]" if self.code else ""
        return f"{self.severity.name} {self.range} {self.message}{tail}"


class DiagnosticCollector:
    """진단을 모으고, 위치(start offset) 순서로 정렬해 돌려준다."""

    def __init__(self) -> None:
        self._items: list[Diagnostic] = []

    def report(self, d: Diagnostic) -> None:
        self._items.append(d)

    def diagnostics(self) -> list[Diagnostic]:
        # 분석은 AST 순회 순서로 진단을 만들지만, 에디터는 위->아래 순으로 보여줘야 한다.
        return sorted(self._items, key=lambda d: d.range.start.offset)

    def is_empty(self) -> bool:
        return not self._items
