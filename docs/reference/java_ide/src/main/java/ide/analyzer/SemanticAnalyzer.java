package ide.analyzer;

import ide.diagnostic.Diagnostic;
import ide.diagnostic.DiagnosticCollector;
import ide.diagnostic.Severity;
import ide.parser.ast.Expression;
import ide.parser.ast.Statement;
import ide.parser.ast.TypeNode;

import java.util.Map;

/**
 * 의미분석기: AST 를 순회하며 스코프/심볼을 구축하고 의미 오류를 진단한다.
 *
 * <p>학습용 honest slice 두 가지만 실제로 구현한다:
 * <ol>
 *   <li>미정의 이름: 참조된 식별자가 스코프 체인에 없으면 E_UNDEF.
 *   <li>타입 검사 맛보기: 원시 타입 선언에 맞지 않는 리터럴 초기값이면 E_TYPE.
 * </ol>
 * 미사용 변수, 재정의, 도달 불가, 오버로딩 해석, 접근 제어 등은 같은 골격에 메서드를
 * 추가하면 된다(README Phase 3 표 참고 — 본 학습 범위에서는 주석).
 */
public final class SemanticAnalyzer {

    private final DiagnosticCollector diagnostics = new DiagnosticCollector();

    /** 원시 타입 → 기대 리터럴 종류(아주 단순한 타입 검사용). */
    private static final Map<String, Expression.LiteralKind> PRIMITIVE_EXPECT = Map.of(
            "int", Expression.LiteralKind.NUMBER,
            "long", Expression.LiteralKind.NUMBER,
            "double", Expression.LiteralKind.NUMBER,
            "float", Expression.LiteralKind.NUMBER,
            "boolean", Expression.LiteralKind.BOOL
    );

    public AnalysisResult analyze(Statement.Block program) {
        Scope global = new Scope(null, Scope.Kind.GLOBAL);
        for (Statement s : program.statements()) {
            analyzeStmt(s, global);
        }
        return new AnalysisResult(global, diagnostics.diagnostics());
    }

    private void analyzeStmt(Statement stmt, Scope scope) {
        switch (stmt) {
            case Statement.VarDecl v -> {
                if (v.initializer() != null) {
                    analyzeExpr(v.initializer(), scope);
                    checkPrimitiveAssignment(v.declaredType(), v.initializer());
                }
                scope.define(new Symbol(v.name(), SymbolKind.VARIABLE, v.range()));
            }
            case Statement.Assign a -> {
                if (scope.lookup(a.name()) == null) {
                    reportUndefined(a.name(), a.range());
                }
                analyzeExpr(a.value(), scope);
            }
            case Statement.ExpressionStmt e -> analyzeExpr(e.expr(), scope);
            case Statement.If i -> {
                analyzeExpr(i.cond(), scope);
                analyzeBlock(i.thenBlock(), scope.newChild(Scope.Kind.BLOCK));
                if (i.elseBlock() != null) {
                    analyzeBlock(i.elseBlock(), scope.newChild(Scope.Kind.BLOCK));
                }
            }
            case Statement.While w -> {
                analyzeExpr(w.cond(), scope);
                analyzeBlock(w.body(), scope.newChild(Scope.Kind.BLOCK));
            }
            case Statement.Block b -> analyzeBlock(b, scope.newChild(Scope.Kind.BLOCK));
            case Statement.Return r -> {
                if (r.value() != null) {
                    analyzeExpr(r.value(), scope);
                }
            }
            case Statement.ClassDecl c -> {
                scope.define(new Symbol(c.name(), SymbolKind.CLASS, c.range()));
                Scope classScope = scope.newChild(Scope.Kind.CLASS);
                for (Statement member : c.members()) {
                    analyzeStmt(member, classScope);
                }
            }
            case Statement.MethodDecl m -> {
                scope.define(new Symbol(m.name(), SymbolKind.METHOD, m.range()));
                Scope methodScope = scope.newChild(Scope.Kind.METHOD);
                for (Statement.Param p : m.params()) {
                    methodScope.define(new Symbol(p.name(), SymbolKind.PARAMETER, m.range()));
                }
                if (m.body() != null) {
                    // 본문 문장을 메서드 스코프에서 직접 분석(파라미터가 보이도록).
                    for (Statement s : m.body().statements()) {
                        analyzeStmt(s, methodScope);
                    }
                }
            }
            case Statement.Error ignored -> { /* 파서 에러 노드는 건너뜀 */ }
        }
    }

    private void analyzeBlock(Statement.Block block, Scope scope) {
        for (Statement s : block.statements()) {
            analyzeStmt(s, scope);
        }
    }

    private void analyzeExpr(Expression expr, Scope scope) {
        switch (expr) {
            case Expression.Identifier id -> {
                if (scope.lookup(id.name()) == null) {
                    reportUndefined(id.name(), id.range());
                }
            }
            case Expression.Binary b -> {
                analyzeExpr(b.left(), scope);
                analyzeExpr(b.right(), scope);
            }
            case Expression.Unary u -> analyzeExpr(u.operand(), scope);
            case Expression.Call c -> {
                // 호출 대상이 단순 식별자(메서드 이름)면 미정의 검사를 건너뛴다.
                // (오버로딩/메서드 해석은 학습 범위 밖.)
                if (!(c.callee() instanceof Expression.Identifier)) {
                    analyzeExpr(c.callee(), scope);
                }
                for (Expression arg : c.arguments()) {
                    analyzeExpr(arg, scope);
                }
            }
            case Expression.Member m -> analyzeExpr(m.target(), scope); // 멤버 이름은 검사 안 함
            case Expression.Literal ignored -> { /* 리터럴은 참조가 아님 */ }
            case Expression.Error ignored -> { /* 불완전 노드 건너뜀 */ }
        }
    }

    /** honest 타입 검사 1건: 원시 타입 선언에 맞지 않는 리터럴 초기값. */
    private void checkPrimitiveAssignment(TypeNode declared, Expression init) {
        Expression.LiteralKind expect = PRIMITIVE_EXPECT.get(declared.name());
        if (expect != null && init instanceof Expression.Literal lit && lit.kind() != expect) {
            diagnostics.report(new Diagnostic(Severity.ERROR,
                    "타입 불일치: " + declared.name() + " 자리에 " + lit.kind() + " 리터럴",
                    init.range(), "E_TYPE"));
        }
    }

    private void reportUndefined(String name, ide.source.Range range) {
        diagnostics.report(new Diagnostic(Severity.ERROR,
                "미정의 이름: '" + name + "'", range, "E_UNDEF"));
    }
}
