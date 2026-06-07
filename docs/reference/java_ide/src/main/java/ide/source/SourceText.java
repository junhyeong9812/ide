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
