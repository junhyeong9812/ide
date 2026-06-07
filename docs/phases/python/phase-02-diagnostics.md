# python Phase 02 — 진단 모델

> **honest slice**: 진단을 모아 위치(offset)순으로 정렬해 돌려준다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_diagnostic.py`**

```python
"""Phase 2 — 진단 모델의 honest slice 검증.

honest slice: collector 에 순서 섞어 report 해도 위치(offset) 순으로 정렬되어 나온다.
"""

from ide.diagnostic import Diagnostic, DiagnosticCollector, Severity
from ide.source import Position, Range


def range_at(offset: int) -> Range:
    return Range(Position(1, offset + 1, offset), Position(1, offset + 2, offset + 1))


def test_collects_and_sorts_by_position():
    c = DiagnosticCollector()
    c.report(Diagnostic(Severity.WARNING, "later", range_at(5), "W001"))
    c.report(Diagnostic(Severity.ERROR, "earlier", range_at(1), "E001"))

    items = c.diagnostics()
    assert len(items) == 2
    assert items[0].message == "earlier"  # offset 1 이 먼저
    assert items[1].message == "later"


def test_severity_is_carried():
    d = Diagnostic(Severity.ERROR, "undefined name 'x'", range_at(0), "E_UNDEF")
    assert d.severity is Severity.ERROR
    assert d.code == "E_UNDEF"


def test_empty_by_default():
    assert DiagnosticCollector().diagnostics() == []
```

## 2. Green — 구현 추가

**`ide/diagnostic.py`**

```python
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
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
