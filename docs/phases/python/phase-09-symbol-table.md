# python Phase 09 — 심볼테이블 / 스코프 (LEGB)

> **honest slice**: 중첩 스코프에서 parent 체인 lookup 과 섀도잉이 동작한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_symbol_table.py`**

```python
"""Phase 9 — 심볼테이블/스코프의 honest slice 검증. Java 와 미러링.

honest slice: 중첩 스코프에서 parent 체인을 따라 lookup 이 실제로 동작한다(LEGB 의 L/E/G).
"""

from ide.analyzer.symbol_table import Scope, ScopeKind, Symbol, SymbolKind
from ide.source import Position, Range

R = Range(Position(1, 1, 0), Position(1, 2, 1))


def var(name: str) -> Symbol:
    return Symbol(name, SymbolKind.VARIABLE, R)


def test_inner_scope_finds_outer_symbol():
    module = Scope(None, ScopeKind.MODULE)
    module.define(var("x"))
    inner = module.new_child(ScopeKind.FUNCTION)
    assert inner.lookup("x").name == "x"   # Enclosing/Global 로 거슬러 발견
    assert inner.lookup_local("x") is None


def test_outer_cannot_see_inner():
    module = Scope(None, ScopeKind.MODULE)
    inner = module.new_child(ScopeKind.FUNCTION)
    inner.define(var("y"))
    assert module.lookup("y") is None


def test_inner_shadows_outer():
    module = Scope(None, ScopeKind.MODULE)
    outer_x = var("x")
    module.define(outer_x)
    inner = module.new_child(ScopeKind.FUNCTION)
    inner_x = var("x")
    inner.define(inner_x)
    assert inner.lookup("x") is inner_x
    assert module.lookup("x") is outer_x


def test_child_registered_in_parent():
    module = Scope(None, ScopeKind.MODULE)
    inner = module.new_child(ScopeKind.FUNCTION)
    assert len(module.children) == 1
    assert inner.parent is module
```

## 2. Green — 구현 추가

**`ide/analyzer/__init__.py`**

```python
"""의미분석 패키지: AST -> 심볼/스코프 + 진단."""
```

**`ide/analyzer/symbol_table.py`**

```python
"""심볼 / 스코프 / 심볼테이블. Java 의 ide.analyzer 와 미러링.

Python 의 스코프 규칙은 LEGB(Local -> Enclosing -> Global -> Built-in).
여기서는 L/E/G 를 parent 체인으로 구현하고, Built-in(print/len/range...)은 분석기에서
모듈 스코프에 미리 심어 처리한다(Phase 10).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from ide.source import Range


class SymbolKind(Enum):
    VARIABLE = auto()
    PARAMETER = auto()
    FUNCTION = auto()
    CLASS = auto()
    MODULE = auto()
    BUILTIN = auto()


@dataclass(frozen=True)
class Symbol:
    """이름 하나에 대한 정적 정보. 정의이동/자동완성/미정의검사의 단위."""

    name: str
    kind: SymbolKind
    defined_at: Range


class ScopeKind(Enum):
    MODULE = auto()
    FUNCTION = auto()
    CLASS = auto()
    COMPREHENSION = auto()


class Scope:
    """스코프 트리의 한 노드. '가까운 스코프 우선 + parent 체인'이 핵심."""

    def __init__(self, parent: Scope | None, kind: ScopeKind) -> None:
        self.parent = parent
        self.kind = kind
        self._symbols: dict[str, Symbol] = {}
        self.children: list[Scope] = []

    def new_child(self, kind: ScopeKind) -> Scope:
        child = Scope(self, kind)
        self.children.append(child)
        return child

    def define(self, symbol: Symbol) -> None:
        self._symbols[symbol.name] = symbol

    def lookup_local(self, name: str) -> Symbol | None:
        return self._symbols.get(name)

    def lookup(self, name: str) -> Symbol | None:
        scope: Scope | None = self
        while scope is not None:
            found = scope._symbols.get(name)
            if found is not None:
                return found
            scope = scope.parent
        return None

    def local_symbols(self) -> list[Symbol]:
        return list(self._symbols.values())
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
