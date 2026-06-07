"""Phase 6 — AST 노드 + 순회의 honest slice 검증. Java AstTest 와 미러링.

honest slice: 노드 트리를 만들고, children() 순회와 to_sexpr(visitor)가 실제로 동작한다.
"""

from ide.parser.ast_nodes import Binary, Literal, LiteralKind
from ide.parser.ast_printer import to_sexpr
from ide.parser.ast_walker import pre_order
from ide.source import Position, Range

R = Range(Position(1, 1, 0), Position(1, 2, 1))


def num(v: str) -> Literal:
    return Literal(R, LiteralKind.NUMBER, v)


def test_children_expose_subtree():
    b = Binary(R, num("1"), "+", num("2"))
    assert b.children() == [b.left, b.right]


def test_pre_order_visits_all_nodes():
    b = Binary(R, num("1"), "+", num("2"))
    assert len(pre_order(b)) == 3


def test_printer_produces_sexpr():
    b = Binary(R, num("1"), "+", num("2"))
    assert to_sexpr(b) == "(+ 1 2)"


def test_node_carries_range():
    assert num("7").range == R
