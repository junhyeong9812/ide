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
