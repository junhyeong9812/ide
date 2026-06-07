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
