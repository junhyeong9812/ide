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
