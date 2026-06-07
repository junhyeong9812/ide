# python Phase 08 — 파서 문장/선언 + 에러 복구

> **honest slice**: def/class/if/while suite 가 파싱되고 에러에서 동기화 복구된다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_parser_statement.py`**

```python
"""Phase 8 — 문장/선언 파서 + 에러 복구의 honest slice 검증. Java 와 미러링.

honest slice: 작은 프로그램이 실제 선언 트리로 파싱되고(INDENT/DEDENT suite),
에러 토큰에서 동기화 복구된다. Python 차이: 블록이 들여쓰기 기반.
"""

from ide.parser import ast_nodes as ast
from ide.parser.parser import Parser


def test_parses_function_with_body():
    src = "def greet(name):\n    return name\n"
    program = Parser(src).parse_program()
    assert len(program) == 1
    fn = program[0]
    assert isinstance(fn, ast.FunctionDef)
    assert fn.name == "greet"
    assert fn.params == ["name"]
    assert len(fn.body) == 1
    assert isinstance(fn.body[0], ast.Return)


def test_parses_local_statements():
    src = "x = 1\nif x:\n    x = 2\nelse:\n    x = 3\nwhile x:\n    x = x\n"
    program = Parser(src).parse_program()
    assert len(program) == 3
    assert isinstance(program[0], ast.Assign)
    assert isinstance(program[1], ast.If)
    assert isinstance(program[2], ast.While)


def test_if_else_branches():
    src = "if a:\n    x = 1\nelse:\n    x = 2\n"
    iff = Parser(src).parse_program()[0]
    assert isinstance(iff, ast.If)
    assert iff.else_body is not None
    assert len(iff.then_body) == 1


def test_class_def():
    src = "class Foo:\n    x = 1\n"
    cls = Parser(src).parse_program()[0]
    assert isinstance(cls, ast.ClassDef)
    assert cls.name == "Foo"
    assert len(cls.body) == 1


def test_error_recovery_synchronizes():
    p = Parser("@ @\nx = 2\n")
    program = p.parse_program()
    assert not p.diagnostics.is_empty()
    assert isinstance(program[-1], ast.Assign)


def test_recovery_keeps_statements_before_and_after_error():
    # codex B5: 에러 전/후 정상 문장이 모두 살아남아야 한다(과도한 skip 방지).
    program = Parser("x = 1\n@ @\ny = 2\n").parse_program()
    assert isinstance(program[0], ast.Assign)   # 전
    assert isinstance(program[-1], ast.Assign)  # 후


def test_missing_expression_reports_diagnostic():
    p = Parser("x = \n")
    p.parse_program()
    assert not p.diagnostics.is_empty()
```

## 2. Green — 구현 추가

`parser.py` 는 Phase 7에서 최종본으로 작성했다. 이 페이즈는 테스트만 추가한다.

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
