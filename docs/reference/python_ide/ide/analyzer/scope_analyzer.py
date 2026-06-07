"""의미분석기 + 분석 결과. Java SemanticAnalyzer 와 미러링.

학습용 honest slice: 미정의 이름(E_UNDEF) 진단 1종만 실제로 구현한다.
미사용 변수/재정의/도달 불가 등은 같은 골격에 메서드를 추가하면 된다(README Phase 3 표).
"""

from __future__ import annotations

from dataclasses import dataclass

from ide.diagnostic import Diagnostic, DiagnosticCollector, Severity
from ide.parser import ast_nodes as ast
from ide.analyzer.symbol_table import Scope, ScopeKind, Symbol, SymbolKind
from ide.source import Range

# LEGB 의 B(Built-in). 학습용으로 흔한 몇 개만.
_BUILTINS = ("print", "len", "range", "str", "int", "float", "bool", "list", "dict")


@dataclass(frozen=True)
class AnalysisResult:
    root_scope: Scope
    diagnostics: list[Diagnostic]


class SemanticAnalyzer:
    def __init__(self) -> None:
        self._diagnostics = DiagnosticCollector()

    def analyze(self, program: list[ast.Statement]) -> AnalysisResult:
        module = Scope(None, ScopeKind.MODULE)
        self._seed_builtins(module)
        for stmt in program:
            self._analyze_stmt(stmt, module)
        return AnalysisResult(module, self._diagnostics.diagnostics())

    def _seed_builtins(self, module: Scope) -> None:
        zero = Range(_p(), _p())
        for name in _BUILTINS:
            module.define(Symbol(name, SymbolKind.BUILTIN, zero))

    def _analyze_stmt(self, stmt: ast.Statement, scope: Scope) -> None:
        if isinstance(stmt, ast.Assign):
            self._analyze_expr(stmt.value, scope)        # RHS 먼저(정의 전 사용 검사)
            # Python 에서 이름의 '정의'는 스코프 내 첫 바인딩이다(이후는 재할당).
            # 정의이동이 첫 도입 지점을 가리키도록 first-binding-wins.
            if scope.lookup_local(stmt.name) is None:
                scope.define(Symbol(stmt.name, SymbolKind.VARIABLE, stmt.range))
        elif isinstance(stmt, ast.ExpressionStmt):
            self._analyze_expr(stmt.expr, scope)
        elif isinstance(stmt, ast.If):
            self._analyze_expr(stmt.cond, scope)
            for s in stmt.then_body:                     # Python: if 는 새 스코프 안 만듦
                self._analyze_stmt(s, scope)
            for s in (stmt.else_body or []):
                self._analyze_stmt(s, scope)
        elif isinstance(stmt, ast.While):
            self._analyze_expr(stmt.cond, scope)
            for s in stmt.body:
                self._analyze_stmt(s, scope)
        elif isinstance(stmt, ast.FunctionDef):
            scope.define(Symbol(stmt.name, SymbolKind.FUNCTION, stmt.range))
            fscope = scope.new_child(ScopeKind.FUNCTION)
            for p in stmt.params:
                fscope.define(Symbol(p, SymbolKind.PARAMETER, stmt.range))
            for s in stmt.body:
                self._analyze_stmt(s, fscope)
        elif isinstance(stmt, ast.ClassDef):
            scope.define(Symbol(stmt.name, SymbolKind.CLASS, stmt.range))
            cscope = scope.new_child(ScopeKind.CLASS)
            for s in stmt.body:
                self._analyze_stmt(s, cscope)
        elif isinstance(stmt, ast.Return):
            if stmt.value is not None:
                self._analyze_expr(stmt.value, scope)
        elif isinstance(stmt, ast.ErrorStmt):
            pass  # 파서 에러 노드는 건너뜀

    def _analyze_expr(self, expr: ast.Expression, scope: Scope) -> None:
        if isinstance(expr, ast.Identifier):
            if scope.lookup(expr.name) is None:
                self._report_undefined(expr.name, expr.range)
        elif isinstance(expr, ast.Binary):
            self._analyze_expr(expr.left, scope)
            self._analyze_expr(expr.right, scope)
        elif isinstance(expr, ast.Unary):
            self._analyze_expr(expr.operand, scope)
        elif isinstance(expr, ast.Call):
            self._analyze_expr(expr.callee, scope)       # Python 은 callee 도 이름(builtin 포함)
            for arg in expr.arguments:
                self._analyze_expr(arg, scope)
        elif isinstance(expr, ast.Member):
            self._analyze_expr(expr.target, scope)       # 멤버 이름은 검사 안 함
        # Literal / ErrorExpr 는 참조가 아니므로 건너뜀

    def _report_undefined(self, name: str, range_: Range) -> None:
        self._diagnostics.report(Diagnostic(
            Severity.ERROR, f"미정의 이름: '{name}'", range_, "E_UNDEF"))


def _p():
    from ide.source import Position
    return Position(1, 1, 0)
