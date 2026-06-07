package ide.parser;

import ide.parser.ast.AstPrinter;
import ide.parser.ast.Expression;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Phase 7 — 표현식 파서(Pratt 우선순위)의 honest slice 검증.
 * honest slice: 연산자 우선순위/결합이 실제 트리 모양으로 반영된다.
 */
class ParserExpressionTest {

    private String parse(String src) {
        Expression e = new Parser(src).parseExpression();
        return AstPrinter.toSExpr(e);
    }

    @Test
    void multiplicationBindsTighterThanAddition() {
        assertEquals("(+ 1 (* 2 3))", parse("1 + 2 * 3"));
    }

    @Test
    void leftAssociativity() {
        assertEquals("(+ (* 1 2) 3)", parse("1 * 2 + 3"));
    }

    @Test
    void comparisonAndLogical() {
        // && 보다 == 가 더 단단히 묶인다.
        assertEquals("(&& (== a b) c)", parse("a == b && c"));
    }

    @Test
    void groupingOverridesPrecedence() {
        assertEquals("(* (+ 1 2) 3)", parse("(1 + 2) * 3"));
    }

    @Test
    void unaryAndCallAndMember() {
        assertEquals("(- x)", parse("-x"));
        assertEquals("(call (. obj f) 1)", parse("obj.f(1)"));
    }
}
