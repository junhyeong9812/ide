package ide.diagnostic;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * 진단을 모으고, 위치 순서로 정렬해 돌려준다.
 *
 * <p>왜 정렬: 분석 단계는 AST 순회 순서대로 진단을 만들지만, 에디터는 "문서 위→아래" 순으로
 * 보여줘야 자연스럽다. 그래서 retrieve 시 start offset 기준으로 정렬한다(honest slice).
 */
public final class DiagnosticCollector {

    private final List<Diagnostic> items = new ArrayList<>();

    public void report(Diagnostic d) {
        items.add(d);
    }

    /** 위치(start offset) 오름차순으로 정렬된 사본을 반환. */
    public List<Diagnostic> diagnostics() {
        List<Diagnostic> sorted = new ArrayList<>(items);
        sorted.sort(Comparator.comparingInt(d -> d.range().start().offset()));
        return sorted;
    }

    public boolean isEmpty() {
        return items.isEmpty();
    }
}
