"""Phase 10 — 의미분석의 honest slice 검증. Java 와 미러링.

honest slice: 미정의 이름(undefined name)을 실제로 진단한다.
Python 차이: 동적 타입이라 타입검사 대신, 할당이 곧 정의이고 builtin(print 등)은 미리 심는다.
"""

from ide.analyzer.scope_analyzer import SemanticAnalyzer
from ide.parser.parser import Parser


def analyze(src: str):
    program = Parser(src).parse_program()
    return SemanticAnalyzer().analyze(program).diagnostics


def test_defined_variable_has_no_error():
    assert analyze("x = 1\ny = x\n") == []


def test_undefined_variable_reported():
    diags = analyze("y = x\n")
    assert len(diags) == 1
    assert diags[0].code == "E_UNDEF"
    assert "x" in diags[0].message


def test_builtin_is_not_undefined():
    # print 는 builtin → 미정의 아님. x 는 정의됨 → 진단 없음.
    assert analyze("x = 1\nprint(x)\n") == []


def test_undefined_inside_call_argument():
    # print 는 builtin 이지만 인자 y 는 미정의.
    diags = analyze("print(y)\n")
    assert len(diags) == 1
    assert diags[0].code == "E_UNDEF"


def test_function_parameter_is_defined():
    assert analyze("def f(a):\n    return a\n") == []
