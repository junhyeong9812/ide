# java Phase 10 — 의미분석 (미정의 이름 + 타입검사)

> **honest slice**: 미정의 이름을 진단(E_UNDEF)하고, int 에 문자열 리터럴이면 E_TYPE.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/analyzer/SemanticAnalyzerTest.java`**

```java
package ide.analyzer;

import ide.diagnostic.Diagnostic;
import ide.parser.Parser;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 10 — 의미분석의 honest slice 검증.
 * honest slice: (1) 미정의 이름(undefined name)을 실제로 진단한다,
 *               (2) Java 정적 타입의 맛보기로 "int 에 문자열 리터럴" 1건을 진단한다.
 */
class SemanticAnalyzerTest {

    private List<Diagnostic> analyze(String src) {
        var program = new Parser(src).parseStatements();
        return new SemanticAnalyzer().analyze(program).diagnostics();
    }

    @Test
    void definedVariableHasNoError() {
        assertTrue(analyze("int x = 1; int y = x;").isEmpty());
    }

    @Test
    void undefinedVariableReported() {
        List<Diagnostic> diags = analyze("int y = x;");
        assertEquals(1, diags.size());
        assertEquals("E_UNDEF", diags.get(0).code());
        assertTrue(diags.get(0).message().contains("x"));
    }

    @Test
    void undefinedInExpressionStatement() {
        assertFalse(analyze("foo;").isEmpty());
    }

    @Test
    void methodCalleeIsNotReportedUndefined() {
        // print 는 호출 대상(메서드 이름)이므로 미정의 검사 대상이 아니다(노이즈 방지).
        // broken/부분 코드에서도 동작해야 한다는 점의 작은 예시.
        assertTrue(analyze("int x = 1; print(x);").isEmpty());
    }

    @Test
    void typeMismatchIntAssignedString() {
        List<Diagnostic> diags = analyze("int x = \"hi\";");
        assertEquals(1, diags.size());
        assertEquals("E_TYPE", diags.get(0).code());
    }
}
```

## 2. Green — 구현 추가

**`src/main/java/ide/analyzer/AnalysisResult.java`**

```java
package ide.analyzer;

import ide.diagnostic.Diagnostic;

import java.util.List;

/**
 * 의미분석 산출물: 루트 스코프(심볼 트리) + 진단 목록.
 * IDE 기능(자동완성/정의이동/에러표시)이 이 결과를 소비한다.
 */
public record AnalysisResult(Scope rootScope, List<Diagnostic> diagnostics) {
}
```

**`src/main/java/ide/analyzer/SemanticAnalyzer.java`**

```java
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
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
