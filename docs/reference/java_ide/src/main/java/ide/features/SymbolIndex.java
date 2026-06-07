package ide.features;

import ide.analyzer.Scope;
import ide.analyzer.Symbol;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 스코프 트리를 평탄화한 심볼 인덱스. 자동완성/정의이동/세션이 공유한다.
 *
 * <p>학습용 단순화: 스코프-위치 정밀 매칭 대신 트리 전체의 심볼을 모은다.
 * 실제 IDE 는 커서 위치의 스코프만 좁혀 보여준다(확장 포인트 — 주석).
 */
public final class SymbolIndex {

    private final List<Symbol> all = new ArrayList<>();
    private final Map<String, Symbol> byName = new LinkedHashMap<>();

    public SymbolIndex(Scope root) {
        collect(root);
    }

    private void collect(Scope scope) {
        for (Symbol s : scope.localSymbols()) {
            all.add(s);
            byName.putIfAbsent(s.name(), s); // 첫 정의 우선
        }
        for (Scope child : scope.children()) {
            collect(child);
        }
    }

    public List<Symbol> all() {
        return List.copyOf(all);
    }

    /** prefix 로 시작하는 심볼 이름들(중복 제거, 정렬). */
    public List<String> namesWithPrefix(String prefix) {
        return byName.keySet().stream()
                .filter(n -> n.startsWith(prefix))
                .sorted()
                .toList();
    }

    public Symbol lookup(String name) {
        return byName.get(name);
    }
}
