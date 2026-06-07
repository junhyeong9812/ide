# python Phase 06 — AST 노드 + 순회

> **honest slice**: 노드 트리를 만들고 children() 순회와 S-식 printer 가 동작한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_ast.py`**

```python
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
```

## 2. Green — 구현 추가

**`ide/parser/__init__.py`**

```python
"""파서 패키지: 토큰 스트림 -> AST."""
```

**`ide/parser/ast_nodes.py`**

```python
"""AST 노드. Java 의 ide.parser.ast 패키지와 미러링.

Java 는 sealed interface 로 종류를 닫지만, Python 은 기반 클래스 + isinstance 로 다룬다.
Python toy subset 은 정적 타입 선언이 없으므로 VarDecl/TypeNode 대신 Assign 을 쓰고,
블록(suite)은 별도 노드 없이 list[Statement] 로 표현한다(Python 문법에 충실).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from ide.source import Range


class AstNode:
    """모든 노드의 기반. range 와 children() 을 제공한다(순회의 토대)."""

    range: Range

    def children(self) -> list[AstNode]:
        raise NotImplementedError


class Expression(AstNode):
    """값을 만들어내는 구문."""


class Statement(AstNode):
    """동작을 수행하거나 무언가를 선언하는 구문."""


class LiteralKind(Enum):
    NUMBER = auto()
    STRING = auto()
    BOOL = auto()
    NONE = auto()


# --- 표현식 ------------------------------------------------------------------

@dataclass(frozen=True)
class Literal(Expression):
    range: Range
    kind: LiteralKind
    value: str

    def children(self) -> list[AstNode]:
        return []


@dataclass(frozen=True)
class Identifier(Expression):
    range: Range
    name: str

    def children(self) -> list[AstNode]:
        return []


@dataclass(frozen=True)
class Binary(Expression):
    range: Range
    left: Expression
    op: str
    right: Expression

    def children(self) -> list[AstNode]:
        return [self.left, self.right]


@dataclass(frozen=True)
class Unary(Expression):
    range: Range
    op: str
    operand: Expression

    def children(self) -> list[AstNode]:
        return [self.operand]


@dataclass(frozen=True)
class Call(Expression):
    range: Range
    callee: Expression
    arguments: list[Expression]

    def children(self) -> list[AstNode]:
        return [self.callee, *self.arguments]


@dataclass(frozen=True)
class Member(Expression):
    range: Range
    target: Expression
    name: str

    def children(self) -> list[AstNode]:
        return [self.target]


@dataclass(frozen=True)
class ErrorExpr(Expression):
    range: Range

    def children(self) -> list[AstNode]:
        return []


# --- 문장/선언 ---------------------------------------------------------------

@dataclass(frozen=True)
class Assign(Statement):
    range: Range
    name: str
    value: Expression

    def children(self) -> list[AstNode]:
        return [self.value]


@dataclass(frozen=True)
class ExpressionStmt(Statement):
    range: Range
    expr: Expression

    def children(self) -> list[AstNode]:
        return [self.expr]


@dataclass(frozen=True)
class If(Statement):
    range: Range
    cond: Expression
    then_body: list[Statement]
    else_body: list[Statement] | None

    def children(self) -> list[AstNode]:
        kids: list[AstNode] = [self.cond, *self.then_body]
        if self.else_body:
            kids.extend(self.else_body)
        return kids


@dataclass(frozen=True)
class While(Statement):
    range: Range
    cond: Expression
    body: list[Statement]

    def children(self) -> list[AstNode]:
        return [self.cond, *self.body]


@dataclass(frozen=True)
class FunctionDef(Statement):
    range: Range
    name: str
    params: list[str]
    body: list[Statement]

    def children(self) -> list[AstNode]:
        return list(self.body)


@dataclass(frozen=True)
class ClassDef(Statement):
    range: Range
    name: str
    body: list[Statement]

    def children(self) -> list[AstNode]:
        return list(self.body)


@dataclass(frozen=True)
class Return(Statement):
    range: Range
    value: Expression | None

    def children(self) -> list[AstNode]:
        return [self.value] if self.value is not None else []


@dataclass(frozen=True)
class ErrorStmt(Statement):
    range: Range

    def children(self) -> list[AstNode]:
        return []
```

**`ide/parser/ast_walker.py`**

```python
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
```

**`ide/parser/ast_printer.py`**

```python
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
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
