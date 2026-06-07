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
