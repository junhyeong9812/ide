# python Phase 00 — 스켈레톤 / 테스트 하네스

> **honest slice**: Python 3.12 + pytest 위에서 smoke test 1개가 green.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_smoke.py`**

```python
"""Phase 0 — 빌드/테스트 하네스가 살아있는지 확인하는 smoke test.

이 테스트가 green이면 Python 3.12 + pytest 파이프라인이 동작한다는 뜻.
"""


def test_harness_works():
    assert 2 + 2 == 4
```

## 2. Green — 구현 추가

**`pyproject.toml`**

```toml
# python_ide 프로젝트 설정 (Python 3.12 + pytest)
#
# 학습 포인트:
# - [tool.pytest.ini_options].pythonpath = ["."] 덕분에 tests/ 에서 `from ide...` 로
#   루트의 ide 패키지를 import 할 수 있다(별도 설치 없이).
[project]
name = "python-ide"
version = "0.1.0"
description = "학습용 Python IDE frontend engine (lexer -> parser -> analyzer -> features)"
requires-python = ">=3.12"

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

**`ide/__init__.py`**

```python
"""학습용 Python IDE frontend engine.

파이프라인: source -> lexer -> parser -> analyzer -> features -> session.
GUI 없이 헤드리스로, 각 단계가 테스트로 검증 가능하게 구성한다.
"""
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
