# java Phase 01 — 소스 모델 (Position/Range/SourceText)

> **honest slice**: offset <-> (line, column) 변환이 실제로 동작한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/source/SourceModelTest.java`**

```java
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
```

## 2. Green — 구현 추가

**`src/main/java/ide/source/Position.java`**

```java
package ide.source;

/**
 * 소스 코드 안의 한 지점.
 *
 * <p>공개 계약(동결): 세 좌표를 모두 보관한다.
 * <ul>
 *   <li>{@code line}   — 1부터 시작(사람이 보는 줄 번호).
 *   <li>{@code column} — 1부터 시작(줄 안에서의 칸 번호).
 *   <li>{@code offset} — 0부터 시작(파일 처음부터의 문자 인덱스).
 * </ul>
 *
 * <p>왜 셋 다 보관하나: 에디터 UI는 (line, column)으로 말하고,
 * 렉서/슬라이스는 offset으로 계산하는 게 빠르다. 둘을 매번 변환하지 않도록 함께 들고 다닌다.
 */
public record Position(int line, int column, int offset) {

    public Position {
        // honest 가드: 음수 좌표는 버그다. 조기에 드러낸다.
        if (line < 1 || column < 1 || offset < 0) {
            throw new IllegalArgumentException(
                    "invalid position: line=" + line + " column=" + column + " offset=" + offset);
        }
    }

    @Override
    public String toString() {
        return line + ":" + column;
    }
}
```

**`src/main/java/ide/source/Range.java`**

```java
package ide.source;

/**
 * 소스 안의 한 구간 [start, end). end는 **exclusive**(half-open).
 *
 * <p>왜 half-open: 두 구간을 이어 붙일 때 경계가 겹치지 않고, 길이 = end.offset - start.offset 로
 * 깔끔하게 떨어진다. (LSP의 Range도 동일한 half-open 규약을 쓴다.)
 *
 * <p>진단(Diagnostic)·토큰(Token)·AST 노드가 모두 Range 로 위치를 표현한다 → 하이라이트/정의이동의 기반.
 */
public record Range(Position start, Position end) {

    /** 이 구간이 주어진 offset 을 포함하는지(끝은 미포함). */
    public boolean contains(int offset) {
        return start.offset() <= offset && offset < end.offset();
    }

    /** 길이(문자 수). */
    public int length() {
        return end.offset() - start.offset();
    }

    @Override
    public String toString() {
        return start + ".." + end;
    }
}
```

**`src/main/java/ide/source/SourceText.java`**

```java
package ide.source;

import java.util.ArrayList;
import java.util.List;

/**
 * 소스 문자열 + 줄 인덱스. IDE 파이프라인의 입력 단위.
 *
 * <p>핵심 자료구조: {@code lineStartOffsets} — 각 줄이 시작하는 offset 표.
 * 예) "ab\ncd" → [0, 3]  (0번째 줄은 offset 0, 1번째 줄은 offset 3에서 시작).
 * 이 표만 있으면 offset ↔ (line, column) 변환을 O(log n) 이진탐색으로 처리한다.
 */
public final class SourceText {

    private final String content;
    private final int[] lineStartOffsets;

    public SourceText(String content) {
        this.content = content;
        this.lineStartOffsets = computeLineStarts(content);
    }

    /** '\n' 다음 위치를 줄 시작으로 기록한다. 항상 0(첫 줄)을 포함한다. */
    private static int[] computeLineStarts(String s) {
        List<Integer> starts = new ArrayList<>();
        starts.add(0);
        for (int i = 0; i < s.length(); i++) {
            if (s.charAt(i) == '\n') {
                starts.add(i + 1);
            }
        }
        int[] arr = new int[starts.size()];
        for (int i = 0; i < arr.length; i++) {
            arr[i] = starts.get(i);
        }
        return arr;
    }

    public String content() {
        return content;
    }

    public int length() {
        return content.length();
    }

    public int lineCount() {
        return lineStartOffsets.length;
    }

    /**
     * offset → Position. honest slice 의 핵심.
     * line = (lineStartOffsets 에서 offset 이하인 가장 큰 항목의 인덱스) + 1.
     */
    public Position positionAt(int offset) {
        if (offset < 0 || offset > content.length()) {
            throw new IndexOutOfBoundsException("offset out of range: " + offset);
        }
        int lineIdx = upperLine(offset);
        int column = offset - lineStartOffsets[lineIdx] + 1; // 1-base
        return new Position(lineIdx + 1, column, offset);
    }

    /** offset 을 포함하는 줄의 0-base 인덱스를 이진탐색으로 찾는다. */
    private int upperLine(int offset) {
        int lo = 0, hi = lineStartOffsets.length - 1, ans = 0;
        while (lo <= hi) {
            int mid = (lo + hi) >>> 1;
            if (lineStartOffsets[mid] <= offset) {
                ans = mid;
                lo = mid + 1;
            } else {
                hi = mid - 1;
            }
        }
        return ans;
    }

    /** Position → offset. (line, column) 의 1-base 를 0-base offset 으로 환산. */
    public int offsetAt(Position p) {
        int lineIdx = p.line() - 1;
        if (lineIdx < 0 || lineIdx >= lineStartOffsets.length) {
            throw new IndexOutOfBoundsException("line out of range: " + p.line());
        }
        return lineStartOffsets[lineIdx] + (p.column() - 1);
    }

    /** [start, end) 구간의 부분 문자열. */
    public String slice(Range range) {
        return content.substring(range.start().offset(), range.end().offset());
    }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
