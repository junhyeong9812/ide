# java Phase 08 — 파서 문장/선언 + 에러 복구

> **honest slice**: 클래스+메서드/지역문이 파싱되고, 에러 토큰에서 다음 문장으로 동기화 복구된다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/parser/ParserStatementTest.java`**

```java
package ide.parser;

import ide.parser.ast.Statement;
import ide.parser.ast.Statement.Block;
import ide.parser.ast.Statement.ClassDecl;
import ide.parser.ast.Statement.MethodDecl;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 8 — 문장/선언 파서 + 에러 복구의 honest slice 검증.
 * honest slice: 작은 프로그램이 실제 선언 트리로 파싱되고, 에러 토큰에서 동기화 복구된다.
 */
class ParserStatementTest {

    @Test
    void parsesClassWithMethod() {
        String src = """
                class Hello {
                    void greet() {
                        return;
                    }
                }
                """;
        Block program = new Parser(src).parseProgram();
        assertEquals(1, program.statements().size());

        ClassDecl cls = assertInstanceOf(ClassDecl.class, program.statements().get(0));
        assertEquals("Hello", cls.name());
        assertEquals(1, cls.members().size());

        MethodDecl m = assertInstanceOf(MethodDecl.class, cls.members().get(0));
        assertEquals("greet", m.name());
        assertEquals("void", m.returnType().name());
    }

    @Test
    void parsesLocalStatements() {
        String src = """
                int x = 1;
                if (x) { x = 2; } else { x = 3; }
                while (x) { x = x; }
                """;
        Block block = new Parser(src).parseStatements();
        assertEquals(3, block.statements().size());
        assertInstanceOf(Statement.VarDecl.class, block.statements().get(0));
        assertInstanceOf(Statement.If.class, block.statements().get(1));
        assertInstanceOf(Statement.While.class, block.statements().get(2));
    }

    @Test
    void ifElseBranchesParsed() {
        Statement.If iff = (Statement.If) new Parser("if (a) { x = 1; } else { x = 2; }")
                .parseStatements().statements().get(0);
        assertTrue(iff.elseBlock() != null);
        assertEquals(1, iff.thenBlock().statements().size());
    }

    @Test
    void errorRecoverySynchronizesToNextStatement() {
        // '@ @' 는 문장을 시작할 수 없는 토큰 → 진단 보고 후 다음 문장으로 동기화.
        Parser p = new Parser("@ @ ;\nx = 2;");
        Block block = p.parseStatements();
        assertFalse(p.diagnostics().isEmpty(), "에러 토큰에 대한 진단이 있어야 한다");
        // 복구 후 'x = 2;' 가 정상 파싱되어 마지막 문장은 Assign 이다.
        Statement last = block.statements().get(block.statements().size() - 1);
        assertInstanceOf(Statement.Assign.class, last);
    }

    @Test
    void recoveryKeepsStatementsBeforeAndAfterError() {
        // codex B5: 에러 전/후 정상 문장이 모두 살아남아야 한다(과도한 skip 방지).
        Block block = new Parser("x = 1;\n@ @ ;\ny = 2;").parseStatements();
        assertInstanceOf(Statement.Assign.class, block.statements().get(0)); // 전
        assertInstanceOf(Statement.Assign.class,
                block.statements().get(block.statements().size() - 1));      // 후
    }

    @Test
    void missingExpressionReportsDiagnostic() {
        Parser p = new Parser("x = ;");
        p.parseStatements();
        assertFalse(p.diagnostics().isEmpty());
    }
}
```

## 2. Green — 구현 추가

`Parser.java` 는 Phase 7에서 최종본으로 작성했다(문장/선언/에러복구 포함). 이 페이즈는 그 동작을 검증하는 테스트만 추가한다.

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
