# java Phase 05 — 렉서 언어고유 (주석/제네릭 <>/@)

> **honest slice**: 주석은 trivia 로 분리, 제네릭 `<` `>` 는 단일 토큰, 어노테이션 `@` 인식.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/lexer/LexerJavaSpecificTest.java`**

```java
package ide.lexer;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 5 — Java 고유 렉싱의 honest slice 검증.
 * honest slice: (1) 주석은 trivia 로 분리되어 파서용 스트림에서 빠진다,
 *               (2) 제네릭 {@code <} {@code >} 는 단일 LT/GT 로 발행된다(>> 로 합치지 않음),
 *               (3) 어노테이션 {@code @} 는 AT 토큰이 된다.
 */
class LexerJavaSpecificTest {

    private List<TokenType> nonTriviaTypes(String src) {
        return new Lexer(src).tokenize().stream()
                .filter(t -> !t.isTrivia())
                .map(Token::type)
                .toList();
    }

    @Test
    void lineCommentIsTrivia() {
        List<Token> all = new Lexer("x // hello\ny").tokenize();
        // 주석 토큰이 존재하고 trivia 다.
        assertTrue(all.stream().anyMatch(t -> t.type() == TokenType.COMMENT && t.isTrivia()));
        // 파서용(트리비아 제외) 스트림은 [IDENTIFIER, IDENTIFIER, EOF]
        assertEquals(
                List.of(TokenType.IDENTIFIER, TokenType.IDENTIFIER, TokenType.EOF),
                nonTriviaTypes("x // hello\ny"));
    }

    @Test
    void blockCommentIsTrivia() {
        assertEquals(
                List.of(TokenType.IDENTIFIER, TokenType.EOF),
                nonTriviaTypes("a /* multi\nline */"));
    }

    @Test
    void genericsAreSingleAngleTokens() {
        // List<String> → IDENTIFIER LT IDENTIFIER GT (렉서는 제네릭/비교를 구분하지 않는다)
        assertEquals(
                List.of(TokenType.IDENTIFIER, TokenType.LT, TokenType.IDENTIFIER,
                        TokenType.GT, TokenType.EOF),
                nonTriviaTypes("List<String>"));
    }

    @Test
    void nestedGenericsDoNotMergeIntoShift() {
        // Map<String, List<Integer>> 의 마지막은 GT, GT (>> 시프트로 합치지 않음)
        List<TokenType> t = nonTriviaTypes("Map<String, List<Integer>>");
        assertEquals(TokenType.GT, t.get(t.size() - 2));
        assertEquals(TokenType.GT, t.get(t.size() - 3));
    }

    @Test
    void annotationAtSign() {
        assertEquals(
                List.of(TokenType.AT, TokenType.IDENTIFIER, TokenType.EOF),
                nonTriviaTypes("@Override"));
    }
}
```

## 2. Green — 구현 추가

`Lexer.java` 는 Phase 4에서 최종본으로 작성했다. 이 페이즈는 그 동작을 검증하는 테스트만 추가하면 통과한다.

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
