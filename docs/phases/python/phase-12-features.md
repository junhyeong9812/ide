# python Phase 12 — 자동완성 + 정의이동

> **honest slice**: prefix 로 완성 후보를 내고 참조->정의 위치를 돌려준다(깨진 코드에서도).

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_features.py`**

```python
"""Phase 12 — 자동완성 + 정의이동의 honest slice 검증. Java 와 미러링.

honest slice: 심볼 인덱스에서 prefix 로 완성 후보를 내고, 참조→정의 위치를 실제로 돌려준다.
깨진/불완전 코드에서도 동작해야 한다.
"""

from ide.features.autocomplete import Completion
from ide.features.goto_definition import GotoDefinition


def test_local_variable_completion_by_prefix():
    # 마지막 줄 'co' 는 불완전 코드 — 그래도 완성이 동작해야 한다.
    src = "count = 1\ntotal = 2\nco"
    comps = Completion().completions_at(src, len(src))
    assert "count" in comps
    assert "total" not in comps


def test_completion_empty_prefix_returns_all():
    src = "a = 1\nb = 2\n"
    comps = Completion().completions_at(src, len(src))
    assert "a" in comps
    assert "b" in comps


def test_goto_definition_returns_declaration_range():
    src = "x = 1\nx = x"
    ref_offset = src.index("x = x")  # 2번째 줄의 참조 x
    rng = GotoDefinition().definition_at(src, ref_offset)
    assert rng is not None
    assert rng.start.offset == 0  # 선언은 offset 0 에서 시작


def test_goto_on_non_identifier_is_none():
    # '=' 위치(offset 2)는 식별자가 아니므로 정의 없음.
    assert GotoDefinition().definition_at("x = 1", 2) is None
```

## 2. Green — 구현 추가

**`ide/features/symbol_index.py`**

```python
"""스코프 트리를 평탄화한 심볼 인덱스. Java SymbolIndex 와 미러링.

학습용 단순화: 스코프-위치 정밀 매칭 대신 트리 전체 심볼을 모은다(확장 포인트).
"""

from __future__ import annotations

from ide.analyzer.symbol_table import Scope, Symbol


class SymbolIndex:
    def __init__(self, root: Scope) -> None:
        self._all: list[Symbol] = []
        self._by_name: dict[str, Symbol] = {}
        self._collect(root)

    def _collect(self, scope: Scope) -> None:
        for s in scope.local_symbols():
            self._all.append(s)
            self._by_name.setdefault(s.name, s)  # 첫 정의 우선
        for child in scope.children:
            self._collect(child)

    def all(self) -> list[Symbol]:
        return list(self._all)

    def names_with_prefix(self, prefix: str) -> list[str]:
        return sorted(n for n in self._by_name if n.startswith(prefix))

    def lookup(self, name: str) -> Symbol | None:
        return self._by_name.get(name)
```

**`ide/features/autocomplete.py`**

```python
"""자동완성(IDE 레이어). Java Completion 과 미러링.

honest slice: 실제 분석 결과의 심볼을 prefix 로 필터(불완전 코드에서도 동작).
"""

from __future__ import annotations

from ide.analyzer.scope_analyzer import SemanticAnalyzer
from ide.features.symbol_index import SymbolIndex
from ide.parser.parser import Parser


class Completion:
    def completions_at(self, source: str, offset: int) -> list[str]:
        prefix = self._prefix_before(source, offset)
        # 깨진 코드여도 파싱/분석 진행(에러 복구 덕분).
        result = SemanticAnalyzer().analyze(Parser(source).parse_program())
        return SymbolIndex(result.root_scope).names_with_prefix(prefix)

    @staticmethod
    def _prefix_before(source: str, offset: int) -> str:
        i = min(offset, len(source))
        while i > 0 and (source[i - 1].isalnum() or source[i - 1] == "_"):
            i -= 1
        return source[i:min(offset, len(source))]
```

**`ide/features/goto_definition.py`**

```python
"""정의로 이동(IDE 레이어). Java GotoDefinition 과 미러링.

honest slice: 커서 토큰 -> 이름 -> 심볼 정의 Range. 없으면 None.
"""

from __future__ import annotations

from ide.analyzer.scope_analyzer import SemanticAnalyzer
from ide.features.symbol_index import SymbolIndex
from ide.lexer.lexer import Lexer
from ide.lexer.token_types import TokenType
from ide.parser.parser import Parser
from ide.source import Range, SourceText


class GotoDefinition:
    def definition_at(self, source: str, offset: int) -> Range | None:
        text = SourceText(source)

        # 1) 커서가 놓인 식별자 토큰 찾기.
        target = None
        for t in Lexer(text).tokenize():
            if t.type is TokenType.IDENTIFIER and t.range.contains(offset):
                target = t
                break
        if target is None:
            return None

        # 2) 분석 후 심볼 인덱스에서 정의 찾기.
        result = SemanticAnalyzer().analyze(Parser(text).parse_program())
        symbol = SymbolIndex(result.root_scope).lookup(target.text)
        return symbol.defined_at if symbol is not None else None
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
