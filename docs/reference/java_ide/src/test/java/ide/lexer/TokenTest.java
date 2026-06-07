package ide.lexer;

import ide.source.Position;
import ide.source.Range;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 3 — 토큰 자료형의 honest slice 검증.
 * honest slice: Token 을 만들고, 동등성/trivia 구분/키워드 분류가 실제로 동작한다.
 */
class TokenTest {

    private Range r() {
        return new Range(new Position(1, 1, 0), new Position(1, 2, 1));
    }

    @Test
    void tokenEquality() {
        Token a = new Token(TokenType.IDENTIFIER, "x", r());
        Token b = new Token(TokenType.IDENTIFIER, "x", r());
        assertEquals(a, b); // record 값 동등성
    }

    @Test
    void commentIsTrivia() {
        Token comment = new Token(TokenType.COMMENT, "// hi", r());
        Token ident = new Token(TokenType.IDENTIFIER, "x", r());
        assertTrue(comment.isTrivia());
        assertFalse(ident.isTrivia());
    }

    @Test
    void keywordClassification() {
        // 식별자처럼 생긴 글자열을 키워드 표로 분류한다.
        assertEquals(TokenType.KEYWORD, TokenType.classifyWord("class"));
        assertEquals(TokenType.IDENTIFIER, TokenType.classifyWord("myVar"));
    }
}
