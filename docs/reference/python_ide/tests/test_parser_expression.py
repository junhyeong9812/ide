"""Phase 7 — 표현식 파서(Pratt 우선순위)의 honest slice 검증. Java 와 미러링.

honest slice: 연산자 우선순위/결합이 실제 트리 모양으로 반영된다.
Python 차이: 논리 연산자가 and/or 키워드다.
"""

from ide.parser.ast_printer import to_sexpr
from ide.parser.parser import Parser


def parse(src: str) -> str:
    return to_sexpr(Parser(src).parse_expression())


def test_multiplication_binds_tighter():
    assert parse("1 + 2 * 3") == "(+ 1 (* 2 3))"


def test_left_associativity():
    assert parse("1 * 2 + 3") == "(+ (* 1 2) 3)"


def test_comparison_and_logical():
    # == 가 and 보다 단단히 묶인다.
    assert parse("a == b and c") == "(and (== a b) c)"


def test_grouping_overrides_precedence():
    assert parse("(1 + 2) * 3") == "(* (+ 1 2) 3)"


def test_unary_call_member():
    assert parse("-x") == "(- x)"
    assert parse("obj.f(1)") == "(call (. obj f) 1)"
