"""AST -> S-식 문자열 출력 visitor. Java AstPrinter 와 미러링.

Python 은 sealed switch 대신 isinstance 분기를 쓴다. 예) 1 + 2 -> (+ 1 2).
"""

from __future__ import annotations

from ide.parser import ast_nodes as ast
from ide.parser.ast_nodes import AstNode


def to_sexpr(node: AstNode) -> str:
    if isinstance(node, ast.Literal):
        return node.value
    if isinstance(node, ast.Identifier):
        return node.name
    if isinstance(node, ast.Binary):
        return f"({node.op} {to_sexpr(node.left)} {to_sexpr(node.right)})"
    if isinstance(node, ast.Unary):
        return f"({node.op} {to_sexpr(node.operand)})"
    if isinstance(node, ast.Member):
        return f"(. {to_sexpr(node.target)} {node.name})"
    if isinstance(node, ast.Call):
        args = "".join(" " + to_sexpr(a) for a in node.arguments)
        return f"(call {to_sexpr(node.callee)}{args})"
    if isinstance(node, ast.ErrorExpr):
        return "<error>"
    # 문장/기타 노드: children() 기반 일반 출력.
    return _generic(node)


def _generic(node: AstNode) -> str:
    label = type(node).__name__.lower()
    kids = node.children()
    if not kids:
        return f"({label})"
    return "(" + label + "".join(" " + to_sexpr(c) for c in kids) + ")"
