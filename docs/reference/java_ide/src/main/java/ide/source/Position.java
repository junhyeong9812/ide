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
