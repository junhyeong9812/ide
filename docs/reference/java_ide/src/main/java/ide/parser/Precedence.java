package ide.parser;

import ide.lexer.TokenType;

import java.util.Map;

/**
 * 이항 연산자 우선순위 표. 숫자가 클수록 더 단단히 묶인다(높은 우선순위).
 *
 * <p>Pratt 파싱(precedence climbing)의 핵심 입력. 예) {@code 1 + 2 * 3} 에서 {@code *}(6) 가
 * {@code +}(5) 보다 높으므로 {@code 2 * 3} 이 먼저 묶인다.
 */
public final class Precedence {

    private Precedence() {}

    public static final int NONE = 0;

    private static final Map<TokenType, Integer> BINARY = Map.ofEntries(
            Map.entry(TokenType.OR, 1),
            Map.entry(TokenType.AND, 2),
            Map.entry(TokenType.EQ, 3),
            Map.entry(TokenType.NEQ, 3),
            Map.entry(TokenType.LT, 4),
            Map.entry(TokenType.GT, 4),
            Map.entry(TokenType.LE, 4),
            Map.entry(TokenType.GE, 4),
            Map.entry(TokenType.PLUS, 5),
            Map.entry(TokenType.MINUS, 5),
            Map.entry(TokenType.STAR, 6),
            Map.entry(TokenType.SLASH, 6),
            Map.entry(TokenType.PERCENT, 6)
    );

    /** 이항 연산자면 우선순위, 아니면 NONE(0). */
    public static int of(TokenType type) {
        return BINARY.getOrDefault(type, NONE);
    }

    public static boolean isBinaryOperator(TokenType type) {
        return BINARY.containsKey(type);
    }
}
