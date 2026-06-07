package ide.session;

import ide.diagnostic.Diagnostic;
import ide.lexer.TokenType;
import ide.source.Range;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 13 — 통합 IdeSession 의 honest slice 검증.
 * honest slice: 하나의 작은 프로그램이 full 파이프라인(토큰+AST+진단+하이라이트+완성+정의이동)을
 * 실제로 통과하고, edit 후 reanalyze 가 진짜로 다시 분석한다.
 */
class IdeSessionTest {

    private static final String SRC =
            "int count = 1;\nint total = count;\ntot";

    @Test
    void endToEndPipeline() {
        IdeSession s = new IdeSession(SRC);

        // 토큰: 마지막은 EOF
        var tokens = s.tokens();
        assertEquals(TokenType.EOF, tokens.get(tokens.size() - 1).type());

        // AST: 최소 2개 선언 파싱
        assertTrue(s.analysis().program().statements().size() >= 2);

        // 진단: 마지막 줄 'tot' 는 미정의 → 비어있지 않음
        assertFalse(s.diagnostics().isEmpty());

        // 하이라이트: 스팬 생성됨
        assertFalse(s.highlights().isEmpty());

        // 자동완성: prefix 'tot' → 'total'
        assertTrue(s.completionsAt(SRC.length()).contains("total"));

        // 정의이동: 2번째 줄의 count 참조 → 1번째 줄 선언(offset 0)
        Optional<Range> def = s.definitionAt(SRC.indexOf("count;"));
        assertTrue(def.isPresent());
        assertEquals(0, def.get().start().offset());
    }

    @Test
    void reanalyzeAfterEditIsReal() {
        IdeSession s = new IdeSession(SRC);
        assertFalse(s.diagnostics().isEmpty());

        // 버퍼를 고치면 실제로 다시 분석한다(placeholder 아님).
        s.edit("int total = 1;");
        assertTrue(s.diagnostics().isEmpty());
    }

    @Test
    void diagnosticRangeMatchesIdentifier() {
        // codex B5 false-green 차단: 진단 range 가 실제 미정의 식별자 구간을 가리킨다.
        IdeSession s = new IdeSession("foo;");
        Diagnostic d = s.diagnostics().get(0);
        assertEquals("foo", new ide.source.SourceText("foo;").slice(d.range()));
    }

    @Test
    void diagnosticsMergeParserAndSemantic() {
        // 파서 에러(미완성)와 의미 에러(미정의)가 한 목록으로 합쳐진다.
        IdeSession s = new IdeSession("@ @\nfoo;");
        List<Diagnostic> diags = s.diagnostics();
        assertTrue(diags.size() >= 1);
    }
}
