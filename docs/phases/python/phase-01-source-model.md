# python Phase 01 — 소스 모델

> **honest slice**: offset <-> (line, column) 변환이 실제로 동작한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_source.py`**

```python
"""Phase 1 — 소스 모델(Position/Range/SourceText)의 honest slice 검증.

honest slice: offset <-> (line, column) 변환이 실제로 동작한다.
공개 계약(동결): Position(line 1-base, column 1-base, offset 0-base),
Range(end exclusive, half-open), SourceText(position_at/offset_at/slice).
"""

from ide.source import Position, Range, SourceText

# 2줄짜리 소스. 첫 줄 "ab\n"(offset 0..2), 둘째 줄 "cd"(offset 3..4).
TEXT = SourceText("ab\ncd")


def test_offset_to_position_first_line():
    p = TEXT.position_at(0)  # 'a'
    assert (p.line, p.column, p.offset) == (1, 1, 0)


def test_offset_to_position_second_line():
    p = TEXT.position_at(3)  # 'c' = 둘째 줄 첫 글자
    assert (p.line, p.column, p.offset) == (2, 1, 3)


def test_position_offset_round_trip():
    for off in range(TEXT.length() + 1):
        p = TEXT.position_at(off)
        assert TEXT.offset_at(p) == off


def test_line_count():
    assert TEXT.line_count() == 2


def test_slice_extracts_range():
    # future pressure test: 멀티라인 range. "b\nc" 추출(offset 1..4, end exclusive)
    r = Range(TEXT.position_at(1), TEXT.position_at(4))
    assert TEXT.slice(r) == "b\nc"
    assert r.start.offset < r.end.offset
```

## 2. Green — 구현 추가

**`ide/source.py`**

```python
"""소스 모델: Position / Range / SourceText.

Java 의 ide.source 패키지와 1:1 미러링. 책임은 동일하고 문법만 Python.
"""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass


@dataclass(frozen=True)
class Position:
    """소스 안의 한 지점.

    공개 계약(동결): 세 좌표 모두 보관.
    - line:   1부터(사람이 보는 줄 번호)
    - column: 1부터(줄 안에서의 칸)
    - offset: 0부터(파일 처음부터의 문자 인덱스)
    """

    line: int
    column: int
    offset: int

    def __post_init__(self) -> None:
        # honest 가드: 음수 좌표는 버그다. 조기에 드러낸다.
        if self.line < 1 or self.column < 1 or self.offset < 0:
            raise ValueError(f"invalid position: {self.line}:{self.column}@{self.offset}")

    def __str__(self) -> str:
        return f"{self.line}:{self.column}"


@dataclass(frozen=True)
class Range:
    """소스 안의 한 구간 [start, end). end 는 exclusive(half-open)."""

    start: Position
    end: Position

    def contains(self, offset: int) -> bool:
        return self.start.offset <= offset < self.end.offset

    def length(self) -> int:
        return self.end.offset - self.start.offset

    def __str__(self) -> str:
        return f"{self.start}..{self.end}"


class SourceText:
    """소스 문자열 + 줄 인덱스. IDE 파이프라인의 입력 단위.

    핵심 자료구조: line_starts — 각 줄이 시작하는 offset 표.
    예) "ab\\ncd" -> [0, 3]. 이 표로 offset <-> (line, column) 을 이진탐색 변환한다.
    """

    def __init__(self, content: str) -> None:
        self._content = content
        self._line_starts = self._compute_line_starts(content)

    @staticmethod
    def _compute_line_starts(s: str) -> list[int]:
        starts = [0]
        for i, ch in enumerate(s):
            if ch == "\n":
                starts.append(i + 1)
        return starts

    @property
    def content(self) -> str:
        return self._content

    def length(self) -> int:
        return len(self._content)

    def line_count(self) -> int:
        return len(self._line_starts)

    def position_at(self, offset: int) -> Position:
        """offset -> Position. honest slice 의 핵심."""
        if offset < 0 or offset > len(self._content):
            raise IndexError(f"offset out of range: {offset}")
        # line_starts 에서 offset 이하인 가장 큰 항목의 인덱스를 이진탐색.
        line_idx = bisect_right(self._line_starts, offset) - 1
        column = offset - self._line_starts[line_idx] + 1  # 1-base
        return Position(line_idx + 1, column, offset)

    def offset_at(self, p: Position) -> int:
        """Position -> offset."""
        line_idx = p.line - 1
        if line_idx < 0 or line_idx >= len(self._line_starts):
            raise IndexError(f"line out of range: {p.line}")
        return self._line_starts[line_idx] + (p.column - 1)

    def slice(self, r: Range) -> str:
        return self._content[r.start.offset : r.end.offset]
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
