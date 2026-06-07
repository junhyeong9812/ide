# java Phase 04 — 렉서 코어

> **honest slice**: 대표 스니펫 `x = 10 + y` 가 실제 토큰 스트림으로 변환된다.

> 참고: 아래 `Lexer.java` 는 Phase 5(주석/제네릭/@) 내용까지 포함한 **최종본**이다. 지금 전부 작성해도 Phase 4 테스트는 그대로 통과하며, Phase 5에서는 테스트만 추가한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/lexer/LexerTest.java`**

```java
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
```

## 2. Green — 구현 추가

**`src/main/java/ide/lexer/Lexer.java`**

```java
package ide.lexer;

import ide.source.Position;
import ide.source.Range;
import ide.source.SourceText;

import java.util.ArrayList;
import java.util.List;

/**
 * 렉서: 소스 문자열 → 토큰 리스트.
 *
 * <p>구조: {@link #next()} 가 한 번에 토큰 하나를 만든다. {@link #tokenize()} 는 EOF 까지 반복한다.
 * 한 글자씩 전진하며(pos), 시작 글자로 무엇을 스캔할지 분기한다.
 *
 * <p>Phase 4(코어): 식별자/키워드, 숫자, 문자열, 문자, 연산자/구분자, EOF.
 * <p>Phase 5(언어 고유)에서 추가: 주석 skip, 어노테이션 {@code @}, 숫자 접미사·텍스트 블록 메모.
 */
public final class Lexer {

    private final SourceText source;
    private final String s;
    private int pos = 0;

    public Lexer(SourceText source) {
        this.source = source;
        this.s = source.content();
    }

    public Lexer(String text) {
        this(new SourceText(text));
    }

    /** EOF 토큰이 나올 때까지 토큰을 모은다(EOF 포함). */
    public List<Token> tokenize() {
        List<Token> tokens = new ArrayList<>();
        Token t;
        do {
            t = next();
            tokens.add(t);
        } while (t.type() != TokenType.EOF);
        return tokens;
    }

    private Token next() {
        skipWhitespace();
        if (atEnd()) {
            return make(TokenType.EOF, pos, pos, "");
        }
        int start = pos;
        char c = peek();
        if (isIdentStart(c)) {
            return scanWord(start);
        }
        if (Character.isDigit(c)) {
            return scanNumber(start);
        }
        if (c == '"') {
            return scanString(start);
        }
        if (c == '\'') {
            return scanChar(start);
        }
        return scanOperator(start);
    }

    // --- 스캐너들 -------------------------------------------------------------

    /** 식별자/키워드: [A-Za-z_$][A-Za-z0-9_$]* */
    private Token scanWord(int start) {
        while (!atEnd() && isIdentPart(peek())) {
            pos++;
        }
        String text = s.substring(start, pos);
        return make(TokenType.classifyWord(text), start, pos, text);
    }

    /**
     * 숫자: 연속된 digit/underscore/dot. (진법 0x·0b, 접미사 L/f 등 세부는 Phase 5 메모.)
     * honest slice 수준에서는 10, 3.14, 100_000 같은 형태를 한 토큰으로 묶는다.
     */
    private Token scanNumber(int start) {
        while (!atEnd() && (Character.isDigit(peek()) || peek() == '_' || peek() == '.')) {
            pos++;
        }
        return make(TokenType.NUMBER, start, pos, s.substring(start, pos));
    }

    /** 문자열 리터럴 "...". 닫는 따옴표 또는 줄 끝까지. (\" 이스케이프 최소 처리.) */
    private Token scanString(int start) {
        pos++; // 여는 "
        while (!atEnd() && peek() != '"' && peek() != '\n') {
            if (peek() == '\\' && pos + 1 < s.length()) {
                pos++; // 이스케이프 다음 글자 건너뜀
            }
            pos++;
        }
        if (!atEnd() && peek() == '"') {
            pos++; // 닫는 "
        }
        // TODO(phase-8): 닫히지 않은 문자열은 진단으로 보고(에러 복구).
        return make(TokenType.STRING, start, pos, s.substring(start, pos));
    }

    /** 문자 리터럴 '.'. */
    private Token scanChar(int start) {
        pos++; // 여는 '
        while (!atEnd() && peek() != '\'' && peek() != '\n') {
            if (peek() == '\\' && pos + 1 < s.length()) {
                pos++;
            }
            pos++;
        }
        if (!atEnd() && peek() == '\'') {
            pos++;
        }
        return make(TokenType.CHAR, start, pos, s.substring(start, pos));
    }

    /**
     * 연산자/구분자. 두 글자 연산자(==, !=, <=, >=, &&, ||)를 먼저 시도.
     * 제네릭 {@code <}{@code >} 도 여기서 단일 LT/GT 로 발행한다(해석은 파서가).
     */
    private Token scanOperator(int start) {
        char c = advance();
        switch (c) {
            case '+': return make(TokenType.PLUS, start);
            case '-': return make(TokenType.MINUS, start);
            case '*': return make(TokenType.STAR, start);
            case '/': return scanSlashOrComment(start); // Phase 5: //, /* */ 주석 분기
            case '%': return make(TokenType.PERCENT, start);
            case '@': return make(TokenType.AT, start); // Phase 5: 어노테이션 @
            case '(': return make(TokenType.LPAREN, start);
            case ')': return make(TokenType.RPAREN, start);
            case '{': return make(TokenType.LBRACE, start);
            case '}': return make(TokenType.RBRACE, start);
            case '[': return make(TokenType.LBRACKET, start);
            case ']': return make(TokenType.RBRACKET, start);
            case ';': return make(TokenType.SEMICOLON, start);
            case ',': return make(TokenType.COMMA, start);
            case '.': return make(TokenType.DOT, start);
            case '=': return matchEq(start, TokenType.EQ, TokenType.ASSIGN);
            case '!': return matchEq(start, TokenType.NEQ, TokenType.NOT);
            case '<': return matchEq(start, TokenType.LE, TokenType.LT);
            case '>': return matchEq(start, TokenType.GE, TokenType.GT);
            case '&': return matchDouble(start, '&', TokenType.AND);
            case '|': return matchDouble(start, '|', TokenType.OR);
            default:
                // 알 수 없는 글자. Phase 5에서 '@'(어노테이션)를 여기서 받아낸다.
                return make(TokenType.ERROR, start, pos, s.substring(start, pos));
        }
    }

    /** '=' 가 뒤따르면 two(예: ==), 아니면 one(예: =). */
    private Token matchEq(int start, TokenType two, TokenType one) {
        if (!atEnd() && peek() == '=') {
            pos++;
            return make(two, start, pos, s.substring(start, pos));
        }
        return make(one, start);
    }

    /**
     * '/' 를 만났을 때: 다음이 '/' 면 줄 주석, '*' 면 블록 주석, 아니면 나눗셈 SLASH.
     * 주석은 COMMENT(trivia) 토큰으로 발행한다 — 파서는 건너뛰고 하이라이터는 색칠한다.
     * 호출 시점에 '/' 는 이미 소비됨(scanOperator 의 advance).
     */
    private Token scanSlashOrComment(int start) {
        if (!atEnd() && peek() == '/') {            // 줄 주석 //
            while (!atEnd() && peek() != '\n') {
                pos++;
            }
            return make(TokenType.COMMENT, start, pos, s.substring(start, pos));
        }
        if (!atEnd() && peek() == '*') {            // 블록 주석 /* ... */ (멀티라인 가능)
            pos++; // '*'
            while (!atEnd() && !(peek() == '*' && pos + 1 < s.length() && s.charAt(pos + 1) == '/')) {
                pos++;
            }
            if (!atEnd()) {
                pos += 2; // 닫는 '*/'
            }
            // TODO(phase-8): 닫히지 않은 블록 주석은 진단으로 보고.
            return make(TokenType.COMMENT, start, pos, s.substring(start, pos));
        }
        return make(TokenType.SLASH, start, pos, s.substring(start, pos)); // 나눗셈
    }

    // NOTE(text block): Java 의 """...""" 텍스트 블록은 여는 \"\"\" 뒤 줄바꿈부터 닫는 \"\"\" 까지를
    // 한 STRING 토큰으로 묶는다. 학습 범위에서는 주석으로만 남긴다(Phase 5 honest slice 밖).
    // NOTE(suffix/radix): 10L, 3.14f, 0xFF, 0b1010 는 scanNumber 에서 접미사/접두사 분기를 추가하면 된다.

    /** 같은 글자가 한 번 더 나오면 두 글자 토큰(예: &&), 아니면 ERROR. */
    private Token matchDouble(int start, char expect, TokenType two) {
        if (!atEnd() && peek() == expect) {
            pos++;
            return make(two, start, pos, s.substring(start, pos));
        }
        return make(TokenType.ERROR, start, pos, s.substring(start, pos));
    }

    // --- 저수준 유틸 ----------------------------------------------------------

    private void skipWhitespace() {
        // Java 는 들여쓰기가 문법이 아니므로 모든 공백/개행을 무시한다.
        while (!atEnd() && Character.isWhitespace(peek())) {
            pos++;
        }
    }

    private boolean isIdentStart(char c) {
        return Character.isLetter(c) || c == '_' || c == '$';
    }

    private boolean isIdentPart(char c) {
        return Character.isLetterOrDigit(c) || c == '_' || c == '$';
    }

    private char peek() {
        return s.charAt(pos);
    }

    private char advance() {
        return s.charAt(pos++);
    }

    private boolean atEnd() {
        return pos >= s.length();
    }

    /** 길이 1 토큰 만들기(start..start+1). */
    private Token make(TokenType type, int start) {
        return make(type, start, start + 1, s.substring(start, start + 1));
    }

    /** start..end 구간 토큰 만들기. Range 는 SourceText 가 offset→Position 변환. */
    private Token make(TokenType type, int start, int end, String text) {
        Position from = source.positionAt(start);
        Position to = source.positionAt(end);
        return new Token(type, text, new Range(from, to));
    }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
