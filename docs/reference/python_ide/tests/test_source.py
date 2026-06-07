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
