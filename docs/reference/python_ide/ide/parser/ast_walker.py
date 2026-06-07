"""AST 범용 순회기. children() 만으로 전위(pre-order) DFS. Java AstWalker 와 미러링."""

from __future__ import annotations

from collections.abc import Callable

from ide.parser.ast_nodes import AstNode


def walk(root: AstNode, action: Callable[[AstNode], None]) -> None:
    action(root)
    for child in root.children():
        walk(child, action)


def pre_order(root: AstNode) -> list[AstNode]:
    out: list[AstNode] = []
    walk(root, out.append)
    return out
