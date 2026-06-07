package ide.features;

import ide.source.Range;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 12 — 자동완성 + 정의이동의 honest slice 검증(지역변수 한정).
 * honest slice: 심볼 인덱스에서 prefix 로 완성 후보를 내고, 참조→정의 위치를 실제로 돌려준다.
 * 깨진/불완전 코드(세미콜론 없는 마지막 줄)에서도 동작해야 한다.
 */
class FeaturesTest {

    @Test
    void localVariableCompletionByPrefix() {
        // 마지막 줄 'co' 는 불완전 코드 — 그래도 완성이 동작해야 한다.
        String src = "int count = 1;\nint total = 2;\nco";
        List<String> comps = new Completion().completionsAt(src, src.length());
        assertTrue(comps.contains("count"));      // prefix 'co' 매칭
        assertFalse(comps.contains("total"));     // prefix 불일치
    }

    @Test
    void completionEmptyPrefixReturnsAll() {
        String src = "int a = 1;\nint b = 2;\n";
        List<String> comps = new Completion().completionsAt(src, src.length());
        assertTrue(comps.contains("a"));
        assertTrue(comps.contains("b"));
    }

    @Test
    void gotoDefinitionReturnsDeclarationRange() {
        String src = "int x = 1;\nx = x;";
        int refOffset = src.indexOf("x = x"); // 2번째 줄의 참조 x
        Optional<Range> def = new GotoDefinition().definitionAt(src, refOffset);
        assertTrue(def.isPresent());
        assertEquals(0, def.get().start().offset()); // 선언은 offset 0("int x...")에서 시작
    }

    @Test
    void gotoOnNonIdentifierIsEmpty() {
        // '=' 위치(offset 6)는 식별자가 아니므로 정의 없음.
        Optional<Range> def = new GotoDefinition().definitionAt("int x = 1;", 6);
        assertTrue(def.isEmpty());
    }
}
