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
