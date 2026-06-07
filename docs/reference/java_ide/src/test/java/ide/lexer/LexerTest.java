package ide.lexer;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Phase 4 — 렉서 코어의 honest slice 검증.
 * honest slice: 대표 스니펫이 실제 토큰 스트림으로 변환된다.
 */
class LexerTest {

    /** 트리비아(주석) 제외, EOF 포함한 타입 목록만 뽑는 헬퍼. */
    private List<TokenType> types(String src) {
        return new Lexer(src).tokenize().stream()
                .filter(t -> !t.isTrivia())
                .map(Token::type)
                .toList();
    }

    @Test
    void tokenizesAssignment() {
        List<Token> tokens = new Lexer("x = 10 + y").tokenize();
        // [IDENTIFIER(x), ASSIGN, NUMBER(10), PLUS, IDENTIFIER(y), EOF]
        assertEquals(TokenType.IDENTIFIER, tokens.get(0).type());
        assertEquals("x", tokens.get(0).text());
        assertEquals(TokenType.ASSIGN, tokens.get(1).type());
        assertEquals(TokenType.NUMBER, tokens.get(2).type());
        assertEquals("10", tokens.get(2).text());
        assertEquals(TokenType.PLUS, tokens.get(3).type());
        assertEquals(TokenType.IDENTIFIER, tokens.get(4).type());
        assertEquals(TokenType.EOF, tokens.get(5).type());
    }

    @Test
    void tokenizesString() {
        List<Token> tokens = new Lexer("\"hello\"").tokenize();
        assertEquals(TokenType.STRING, tokens.get(0).type());
        assertEquals("\"hello\"", tokens.get(0).text());
    }

    @Test
    void recognizesTwoCharOperators() {
        assertEquals(
                List.of(TokenType.IDENTIFIER, TokenType.EQ, TokenType.IDENTIFIER, TokenType.EOF),
                types("a == b"));
    }

    @Test
    void keywordVsIdentifier() {
        // 'class' 는 KEYWORD, 'Hello' 는 IDENTIFIER
        List<Token> tokens = new Lexer("class Hello").tokenize();
        assertEquals(TokenType.KEYWORD, tokens.get(0).type());
        assertEquals(TokenType.IDENTIFIER, tokens.get(1).type());
    }

    @Test
    void emptySourceIsJustEof() {
        // 경계값: 빈 소스는 EOF 하나만.
        List<Token> tokens = new Lexer("").tokenize();
        assertEquals(1, tokens.size());
        assertEquals(TokenType.EOF, tokens.get(0).type());
    }

    @Test
    void tokenRangeIsCorrect() {
        // future pressure test: 토큰 range 가 정확한 구간을 가리킨다.
        Token num = new Lexer("ab 42").tokenize().get(1); // NUMBER(42), offset 3..5
        assertEquals(3, num.range().start().offset());
        assertEquals(5, num.range().end().offset());
    }
}
