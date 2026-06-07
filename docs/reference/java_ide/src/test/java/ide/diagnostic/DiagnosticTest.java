package ide.diagnostic;

import ide.source.Position;
import ide.source.Range;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Phase 2 — 진단 모델의 honest slice 검증.
 * honest slice: collector 에 순서 섞어 add 해도 위치(offset) 순으로 정렬되어 나온다.
 */
class DiagnosticTest {

    private Range rangeAt(int offset) {
        Position p = new Position(1, offset + 1, offset);
        Position e = new Position(1, offset + 2, offset + 1);
        return new Range(p, e);
    }

    @Test
    void collectsAndSortsByPosition() {
        DiagnosticCollector c = new DiagnosticCollector();
        c.report(new Diagnostic(Severity.WARNING, "later", rangeAt(5), "W001"));
        c.report(new Diagnostic(Severity.ERROR, "earlier", rangeAt(1), "E001"));

        List<Diagnostic> all = c.diagnostics();
        assertEquals(2, all.size());
        assertEquals("earlier", all.get(0).message()); // offset 1 이 먼저
        assertEquals("later", all.get(1).message());
    }

    @Test
    void severityIsCarried() {
        Diagnostic d = new Diagnostic(Severity.ERROR, "undefined name 'x'", rangeAt(0), "E_UNDEF");
        assertEquals(Severity.ERROR, d.severity());
        assertEquals("E_UNDEF", d.code());
    }

    @Test
    void emptyByDefault() {
        assertEquals(0, new DiagnosticCollector().diagnostics().size());
    }
}
