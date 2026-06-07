"""Phase 11 — 구문 하이라이팅의 honest slice 검증. Java 와 미러링.

honest slice: 토큰 스트림이 (range, style) 스팬 리스트로 실제 변환된다(주석 포함).
"""

from ide.features.highlighter import Highlighter


def test_produces_styled_spans():
    spans = Highlighter().highlight("x = 10  # hi")
    styles = {s.style for s in spans}
    assert {"identifier", "operator", "number", "comment"} <= styles


def test_first_token_is_keyword():
    spans = Highlighter().highlight("def f():\n    x = 1\n")
    assert spans[0].style == "keyword"  # 'def'


def test_number_styled_as_number():
    spans = Highlighter().highlight("42")
    assert spans[0].style == "number"
