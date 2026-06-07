package ide.analyzer;

import ide.source.Position;
import ide.source.Range;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;

/**
 * Phase 9 — 심볼테이블/스코프의 honest slice 검증.
 * honest slice: 중첩 스코프에서 parent 체인을 따라 lookup 이 실제로 동작한다(+ 섀도잉).
 */
class SymbolTableTest {

    private static final Range R = new Range(new Position(1, 1, 0), new Position(1, 2, 1));

    private Symbol var(String name) {
        return new Symbol(name, SymbolKind.VARIABLE, R);
    }

    @Test
    void innerScopeFindsOuterSymbol() {
        Scope global = new Scope(null, Scope.Kind.GLOBAL);
        global.define(var("x"));
        Scope inner = global.newChild(Scope.Kind.BLOCK);

        assertEquals("x", inner.lookup("x").name()); // parent 체인 타고 발견
        assertNull(inner.lookupLocal("x"));           // 지역에는 없음
    }

    @Test
    void outerCannotSeeInner() {
        Scope global = new Scope(null, Scope.Kind.GLOBAL);
        Scope inner = global.newChild(Scope.Kind.BLOCK);
        inner.define(var("y"));
        assertNull(global.lookup("y"));
    }

    @Test
    void innerShadowsOuter() {
        Scope global = new Scope(null, Scope.Kind.GLOBAL);
        Symbol outerX = var("x");
        global.define(outerX);
        Scope inner = global.newChild(Scope.Kind.BLOCK);
        Symbol innerX = var("x");
        inner.define(innerX);

        assertSame(innerX, inner.lookup("x"));   // 가까운 스코프 우선
        assertSame(outerX, global.lookup("x"));
    }

    @Test
    void childRegisteredInParent() {
        Scope global = new Scope(null, Scope.Kind.GLOBAL);
        Scope inner = global.newChild(Scope.Kind.METHOD);
        assertEquals(1, global.children().size());
        assertSame(global, inner.parent());
    }
}
