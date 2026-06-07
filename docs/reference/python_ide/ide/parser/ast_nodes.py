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
