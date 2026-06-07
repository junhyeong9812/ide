# java Phase 09 — 심볼테이블 / 스코프

> **honest slice**: 중첩 스코프에서 parent 체인 lookup 과 섀도잉이 동작한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/analyzer/SymbolTableTest.java`**

```java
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
```

## 2. Green — 구현 추가

**`src/main/java/ide/analyzer/SymbolKind.java`**

```java
package ide.analyzer;

/** 심볼의 종류. Java 의 정적 구조를 반영한다. */
public enum SymbolKind {
    VARIABLE,
    PARAMETER,
    FIELD,
    METHOD,
    CLASS,
    PACKAGE
}
```

**`src/main/java/ide/analyzer/Symbol.java`**

```java
package ide.analyzer;

import ide.source.Range;

/**
 * 이름 하나에 대한 정적 정보. "정의로 이동"·"자동완성"·"미정의 검사"의 단위.
 *
 * <p>학습 범위에서는 name + kind + definedAt(정의 위치)만 담는다.
 * 실제 IDE 는 여기에 타입 정보·수식어·오버로드 시그니처 등을 더 붙인다(주석 참고).
 */
public record Symbol(String name, SymbolKind kind, Range definedAt) {
    // NOTE(확장): MethodSymbol(파라미터 타입/반환 타입), ClassSymbol(상위클래스/멤버맵) 등으로
    // 세분화하면 오버로딩 해석·접근 제어 검사를 붙일 수 있다.
}
```

**`src/main/java/ide/analyzer/Scope.java`**

```java
package ide.analyzer;

import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 스코프(이름 공간) 트리의 한 노드.
 *
 * <p>핵심 동작:
 * <ul>
 *   <li>{@link #define(Symbol)} — 이 스코프에 이름을 등록.
 *   <li>{@link #lookupLocal(String)} — 이 스코프만 검색.
 *   <li>{@link #lookup(String)} — 못 찾으면 parent 로 거슬러 올라가며 검색(섀도잉/렉시컬 스코프).
 * </ul>
 *
 * <p>Java 의 스코프는 클래스 계층/패키지/접근제어로 더 복잡하지만, 학습 핵심은
 * "가까운 스코프 우선 + parent 체인" 이다.
 */
public final class Scope {

    /** 스코프 종류. Java: 클래스/메서드/블록 등. */
    public enum Kind { GLOBAL, CLASS, METHOD, BLOCK }

    private final Scope parent;
    private final Kind kind;
    private final Map<String, Symbol> symbols = new LinkedHashMap<>();
    private final List<Scope> children = new ArrayList<>();

    public Scope(Scope parent, Kind kind) {
        this.parent = parent;
        this.kind = kind;
    }

    /** 자식 스코프를 만들고 부모-자식 관계를 연결. */
    public Scope newChild(Kind childKind) {
        Scope child = new Scope(this, childKind);
        children.add(child);
        return child;
    }

    /** 이 스코프에 심볼 등록. 같은 이름이 있으면 덮어쓴다(재정의 검사는 분석기 몫). */
    public void define(Symbol symbol) {
        symbols.put(symbol.name(), symbol);
    }

    /** 이 스코프에서만 찾는다. */
    public Symbol lookupLocal(String name) {
        return symbols.get(name);
    }

    /** 이 스코프 → parent → ... 순으로 찾는다(렉시컬 스코프). 없으면 null. */
    public Symbol lookup(String name) {
        for (Scope s = this; s != null; s = s.parent) {
            Symbol found = s.symbols.get(name);
            if (found != null) {
                return found;
            }
        }
        return null;
    }

    public Scope parent() { return parent; }

    public Kind kind() { return kind; }

    public List<Scope> children() { return List.copyOf(children); }

    /** 이 스코프의 지역 심볼들(자동완성에서 사용). */
    public Collection<Symbol> localSymbols() { return symbols.values(); }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
