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
