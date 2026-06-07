package ide.lexer;

import ide.source.Range;

/**
 * 하나의 토큰: 종류 + 원문(lexeme) + 위치.
 *
 * <p>공개 계약(동결): type + text + range. range 덕분에 토큰 하나하나가 소스의 어느 구간인지
 * 알 수 있어, 하이라이트/정의이동/진단이 정확한 구간을 가리킨다.
 *
 * <p>트리비아: 주석은 토큰으로 만들되 {@link #isTrivia()} 로 표시한다. 파서는 트리비아를 건너뛰고,
 * 하이라이터는 트리비아도 색칠한다(같은 토큰 스트림을 두 소비자가 다르게 사용).
 */
public record Token(TokenType type, String text, Range range) {

    public boolean isTrivia() {
        return type == TokenType.COMMENT;
    }

    public boolean is(TokenType t) {
        return type == t;
    }

    @Override
    public String toString() {
        return type + (text.isEmpty() ? "" : ":" + text);
    }
}
