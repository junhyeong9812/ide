# java Phase 03 — 토큰 (TokenType/Token)

> **honest slice**: Token 생성·동등성·trivia 구분·키워드 분류가 동작한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/lexer/TokenTest.java`**

```java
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
```

## 2. Green — 구현 추가

**`src/main/java/ide/lexer/TokenType.java`**

```java
package ide.lexer;

import java.util.Set;

/**
 * 토큰의 종류.
 *
 * <p>설계 결정: 키워드는 종류마다 enum 상수를 만들지 않고 {@link #KEYWORD} 하나로 두고
 * 실제 단어(text)는 Token 이 들고 있다(README 의 "KEYWORD:public" 표기와 일치). 이렇게 하면
 * 키워드를 추가해도 enum 이 폭발하지 않는다.
 *
 * <p>제네릭 난관(README): {@code <}, {@code >} 는 렉서에서 구분하지 않고 항상 단일 토큰
 * {@link #LT}/{@link #GT} 로 발행한다. "제네릭인지 비교인지"는 파서가 문맥으로 결정한다.
 */
public enum TokenType {
    // 단어류
    IDENTIFIER,
    KEYWORD,

    // 리터럴
    NUMBER,   // 42, 0xFF, 3.14, 100_000 (세부 진법/접미사는 Lexer phase 4~5에서)
    STRING,   // "hello", 텍스트 블록 """..."""
    CHAR,     // 'a'

    // 연산자
    PLUS, MINUS, STAR, SLASH, PERCENT,
    ASSIGN,            // =
    EQ, NEQ,           // == !=
    LT, GT, LE, GE,    // < > <= >=  (LT/GT 는 제네릭에도 쓰임 — 파서가 해석)
    AND, OR, NOT,      // && || !

    // 구분자
    LPAREN, RPAREN,    // ( )
    LBRACE, RBRACE,    // { }
    LBRACKET, RBRACKET,// [ ]
    SEMICOLON, COMMA, DOT,
    AT,                // @ (어노테이션)

    // 트리비아/특수
    COMMENT,           // // ... , /* ... */  (파서는 무시, 하이라이터는 사용)
    EOF,               // 입력 끝
    ERROR;             // 알 수 없는 문자(에러 복구용)

    /** Java 키워드 집합(toy subset + README 목록 일부). */
    private static final Set<String> KEYWORDS = Set.of(
            "public", "private", "protected", "static", "final", "abstract",
            "class", "interface", "extends", "implements", "enum", "record",
            "void", "int", "long", "double", "float", "boolean", "char", "byte", "short",
            "if", "else", "for", "while", "do", "switch", "case", "break", "continue",
            "return", "new", "this", "super", "try", "catch", "finally", "throw", "throws",
            "import", "package", "instanceof", "true", "false", "null", "var"
    );

    /** 식별자처럼 생긴 단어가 키워드면 KEYWORD, 아니면 IDENTIFIER 로 분류. */
    public static TokenType classifyWord(String word) {
        return KEYWORDS.contains(word) ? KEYWORD : IDENTIFIER;
    }
}
```

**`src/main/java/ide/lexer/Token.java`**

```java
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
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
