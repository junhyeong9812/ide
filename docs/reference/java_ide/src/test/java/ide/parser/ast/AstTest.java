package ide.parser.ast;

import ide.parser.ast.Expression.Binary;
import ide.parser.ast.Expression.Literal;
import ide.parser.ast.Expression.LiteralKind;
import ide.source.Position;
import ide.source.Range;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Phase 6 — AST 노드 + 순회의 honest slice 검증.
 * honest slice: 노드 트리를 만들고, children() 순회와 AstPrinter(visitor)가 실제로 동작한다.
 */
class AstTest {

    private static final Range R = new Range(new Position(1, 1, 0), new Position(1, 2, 1));

    private Literal num(String v) {
        return new Literal(R, LiteralKind.NUMBER, v);
    }

    @Test
    void childrenExposeSubtree() {
        Binary b = new Binary(R, num("1"), "+", num("2"));
        assertEquals(List.of(b.left(), b.right()), b.children());
    }

    @Test
    void preOrderWalkVisitsAllNodes() {
        Binary b = new Binary(R, num("1"), "+", num("2"));
        // binary + 두 리터럴 = 3개
        assertEquals(3, AstWalker.preOrder(b).size());
    }

    @Test
    void astPrinterProducesSExpr() {
        Binary b = new Binary(R, num("1"), "+", num("2"));
        assertEquals("(+ 1 2)", AstPrinter.toSExpr(b));
    }

    @Test
    void nodeCarriesRange() {
        assertEquals(R, num("7").range());
    }
}
