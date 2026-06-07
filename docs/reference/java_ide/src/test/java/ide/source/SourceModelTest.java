package ide.source;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 1 — 소스 모델(Position/Range/SourceText)의 honest slice 검증.
 * honest slice: offset <-> (line, column) 변환이 실제로 동작한다.
 *
 * 공개 계약(동결): Position(line 1-base, column 1-base, offset 0-base),
 * Range(end exclusive, half-open), SourceText(positionAt/offsetAt/slice).
 */
class SourceModelTest {

    // 2줄짜리 소스. 첫 줄 "ab\n" (offset 0..2, '\n'=2), 둘째 줄 "cd" (offset 3..4).
    private final SourceText text = new SourceText("ab\ncd");

    @Test
    void offsetToPosition_firstLine() {
        Position p = text.positionAt(0); // 'a'
        assertEquals(1, p.line());
        assertEquals(1, p.column());
        assertEquals(0, p.offset());
    }

    @Test
    void offsetToPosition_secondLine() {
        Position p = text.positionAt(3); // 'c' = 둘째 줄 첫 글자
        assertEquals(2, p.line());
        assertEquals(1, p.column());
        assertEquals(3, p.offset());
    }

    @Test
    void positionToOffset_roundTrip() {
        // 모든 offset 에 대해 positionAt -> offsetAt 왕복이 항등이어야 한다.
        for (int off = 0; off <= text.length(); off++) {
            Position p = text.positionAt(off);
            assertEquals(off, text.offsetAt(p), "round-trip at offset " + off);
        }
    }

    @Test
    void lineCount() {
        assertEquals(2, text.lineCount());
    }

    @Test
    void slice_extractsRange() {
        // future pressure test: 멀티라인 range. "b\nc" 추출 (offset 1..4, end exclusive)
        Range r = new Range(text.positionAt(1), text.positionAt(4));
        assertEquals("b\nc", text.slice(r));
        assertTrue(r.start().offset() < r.end().offset());
    }
}
