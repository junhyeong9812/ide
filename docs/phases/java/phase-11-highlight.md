# java Phase 11 — 구문 하이라이팅

> **honest slice**: 토큰 스트림이 (range, style) 스팬 리스트로 변환된다(주석 포함).

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/features/HighlighterTest.java`**

```java
package ide.features;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 11 — 구문 하이라이팅의 honest slice 검증.
 * honest slice: 토큰 스트림이 (range, style) 스팬 리스트로 실제 변환된다(주석 포함).
 */
class HighlighterTest {

    @Test
    void producesStyledSpans() {
        List<HighlightSpan> spans = new Highlighter().highlight("int x = 10; // hi");
        Set<String> styles = spans.stream().map(HighlightSpan::style).collect(Collectors.toSet());
        // 키워드/식별자/연산자/숫자/주석 스타일이 모두 등장해야 한다.
        assertTrue(styles.containsAll(Set.of("keyword", "identifier", "operator", "number", "comment")));
    }

    @Test
    void firstTokenIsKeyword() {
        List<HighlightSpan> spans = new Highlighter().highlight("int x = 10;");
        HighlightSpan first = spans.get(0);
        assertEquals("keyword", first.style());
        assertEquals(0, first.range().start().offset());
    }

    @Test
    void numberStyledAsNumber() {
        List<HighlightSpan> spans = new Highlighter().highlight("42");
        assertEquals("number", spans.get(0).style());
    }
}
```

## 2. Green — 구현 추가

**`src/main/java/ide/features/HighlightSpan.java`**

```java
package ide.features;

import ide.source.Range;

/**
 * 하이라이트 한 조각: 소스 구간 + 스타일 이름.
 * 에디터(GUI)는 style 이름을 색상으로 매핑한다(README 4-1 TOKEN_COLORS). 헤드리스에서는 문자열로 둔다.
 */
public record HighlightSpan(Range range, String style) {
}
```

**`src/main/java/ide/features/Highlighter.java`**

```java
package ide.features;

import ide.lexer.Lexer;
import ide.lexer.Token;
import ide.lexer.TokenType;
import ide.source.SourceText;

import java.util.ArrayList;
import java.util.List;

/**
 * 구문 하이라이터: 토큰을 스타일 스팬으로 변환한다(IDE 레이어, 컴파일러와 분리).
 *
 * <p>하이라이트는 렉서 단계만으로 충분히 빠르다(파싱 불필요) — 그래서 타이핑 중 실시간 적용이 쉽다.
 * 주석(trivia)도 색칠해야 하므로 트리비아를 버리지 않고 함께 처리한다.
 */
public final class Highlighter {

    public List<HighlightSpan> highlight(String source) {
        return highlight(new SourceText(source));
    }

    public List<HighlightSpan> highlight(SourceText source) {
        List<HighlightSpan> spans = new ArrayList<>();
        for (Token t : new Lexer(source).tokenize()) {
            if (t.type() == TokenType.EOF) {
                continue;
            }
            spans.add(new HighlightSpan(t.range(), styleFor(t.type())));
        }
        return spans;
    }

    /** 토큰 종류 → 스타일 이름. (색상 매핑은 에디터 책임.) */
    private String styleFor(TokenType type) {
        return switch (type) {
            case KEYWORD -> "keyword";
            case NUMBER -> "number";
            case STRING, CHAR -> "string";
            case COMMENT -> "comment";
            case IDENTIFIER -> "identifier";
            case AT -> "annotation";
            case PLUS, MINUS, STAR, SLASH, PERCENT, ASSIGN, EQ, NEQ,
                 LT, GT, LE, GE, AND, OR, NOT -> "operator";
            case LPAREN, RPAREN, LBRACE, RBRACE, LBRACKET, RBRACKET,
                 SEMICOLON, COMMA, DOT -> "punctuation";
            case ERROR -> "error";
            default -> "text";
        };
    }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
