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
