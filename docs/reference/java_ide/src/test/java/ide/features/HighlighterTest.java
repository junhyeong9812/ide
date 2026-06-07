package ide.features;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 11 — 구문 하이라이팅의 honest slice 검증.
 * honest slice: 토큰 스트림이 (range, style) 스팬 리스트로 실제 변환된다(주석 포함).
 */
class HighlighterTest {

    @Test
    void producesStyledSpans() {
        List<HighlightSpan> spans = new Highlighter().highlight("int x = 10; // hi");
        Set<String> styles = spans.stream().map(HighlightSpan::style).collect(Collectors.toSet());
        // 키워드/식별자/연산자/숫자/주석 스타일이 모두 등장해야 한다.
        assertTrue(styles.containsAll(Set.of("keyword", "identifier", "operator", "number", "comment")));
    }

    @Test
    void firstTokenIsKeyword() {
        List<HighlightSpan> spans = new Highlighter().highlight("int x = 10;");
        HighlightSpan first = spans.get(0);
        assertEquals("keyword", first.style());
        assertEquals(0, first.range().start().offset());
    }

    @Test
    void numberStyledAsNumber() {
        List<HighlightSpan> spans = new Highlighter().highlight("42");
        assertEquals("number", spans.get(0).style());
    }
}
