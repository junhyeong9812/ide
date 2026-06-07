# java Phase 12 — 자동완성 + 정의이동 (지역변수)

> **honest slice**: prefix 로 완성 후보를 내고 참조->정의 위치를 돌려준다(깨진 코드에서도).

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/features/FeaturesTest.java`**

```java
package ide.features;

import ide.source.Range;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 12 — 자동완성 + 정의이동의 honest slice 검증(지역변수 한정).
 * honest slice: 심볼 인덱스에서 prefix 로 완성 후보를 내고, 참조→정의 위치를 실제로 돌려준다.
 * 깨진/불완전 코드(세미콜론 없는 마지막 줄)에서도 동작해야 한다.
 */
class FeaturesTest {

    @Test
    void localVariableCompletionByPrefix() {
        // 마지막 줄 'co' 는 불완전 코드 — 그래도 완성이 동작해야 한다.
        String src = "int count = 1;\nint total = 2;\nco";
        List<String> comps = new Completion().completionsAt(src, src.length());
        assertTrue(comps.contains("count"));      // prefix 'co' 매칭
        assertFalse(comps.contains("total"));     // prefix 불일치
    }

    @Test
    void completionEmptyPrefixReturnsAll() {
        String src = "int a = 1;\nint b = 2;\n";
        List<String> comps = new Completion().completionsAt(src, src.length());
        assertTrue(comps.contains("a"));
        assertTrue(comps.contains("b"));
    }

    @Test
    void gotoDefinitionReturnsDeclarationRange() {
        String src = "int x = 1;\nx = x;";
        int refOffset = src.indexOf("x = x"); // 2번째 줄의 참조 x
        Optional<Range> def = new GotoDefinition().definitionAt(src, refOffset);
        assertTrue(def.isPresent());
        assertEquals(0, def.get().start().offset()); // 선언은 offset 0("int x...")에서 시작
    }

    @Test
    void gotoOnNonIdentifierIsEmpty() {
        // '=' 위치(offset 6)는 식별자가 아니므로 정의 없음.
        Optional<Range> def = new GotoDefinition().definitionAt("int x = 1;", 6);
        assertTrue(def.isEmpty());
    }
}
```

## 2. Green — 구현 추가

**`src/main/java/ide/features/SymbolIndex.java`**

```java
package ide.features;

import ide.analyzer.Scope;
import ide.analyzer.Symbol;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 스코프 트리를 평탄화한 심볼 인덱스. 자동완성/정의이동/세션이 공유한다.
 *
 * <p>학습용 단순화: 스코프-위치 정밀 매칭 대신 트리 전체의 심볼을 모은다.
 * 실제 IDE 는 커서 위치의 스코프만 좁혀 보여준다(확장 포인트 — 주석).
 */
public final class SymbolIndex {

    private final List<Symbol> all = new ArrayList<>();
    private final Map<String, Symbol> byName = new LinkedHashMap<>();

    public SymbolIndex(Scope root) {
        collect(root);
    }

    private void collect(Scope scope) {
        for (Symbol s : scope.localSymbols()) {
            all.add(s);
            byName.putIfAbsent(s.name(), s); // 첫 정의 우선
        }
        for (Scope child : scope.children()) {
            collect(child);
        }
    }

    public List<Symbol> all() {
        return List.copyOf(all);
    }

    /** prefix 로 시작하는 심볼 이름들(중복 제거, 정렬). */
    public List<String> namesWithPrefix(String prefix) {
        return byName.keySet().stream()
                .filter(n -> n.startsWith(prefix))
                .sorted()
                .toList();
    }

    public Symbol lookup(String name) {
        return byName.get(name);
    }
}
```

**`src/main/java/ide/features/Completion.java`**

```java
package ide.features;

import ide.analyzer.AnalysisResult;
import ide.analyzer.SemanticAnalyzer;
import ide.parser.Parser;
import ide.source.SourceText;

import java.util.List;

/**
 * 자동완성(IDE 레이어). 커서 직전의 식별자 prefix 로 후보 심볼 이름을 추린다.
 *
 * <p>honest slice: 실제 분석 결과의 심볼을 prefix 로 필터한다(불완전 코드에서도 동작).
 * 타입 기반 멤버 완성(`.` 뒤)·스코프 정밀 필터는 확장 포인트(주석).
 */
public final class Completion {

    public List<String> completionsAt(String source, int offset) {
        // 1) 커서 직전 식별자 prefix 추출.
        String prefix = prefixBefore(source, offset);
        // 2) 깨진 코드여도 파싱/분석은 진행(에러 복구 덕분).
        AnalysisResult result = new SemanticAnalyzer()
                .analyze(new Parser(new SourceText(source)).parseStatements());
        // 3) 심볼 인덱스에서 prefix 매칭.
        return new SymbolIndex(result.rootScope()).namesWithPrefix(prefix);
    }

    /** offset 직전의 연속된 식별자 문자들을 prefix 로 반환. */
    private String prefixBefore(String source, int offset) {
        int i = Math.min(offset, source.length());
        while (i > 0 && isIdentPart(source.charAt(i - 1))) {
            i--;
        }
        return source.substring(i, Math.min(offset, source.length()));
    }

    private boolean isIdentPart(char c) {
        return Character.isLetterOrDigit(c) || c == '_' || c == '$';
    }
}
```

**`src/main/java/ide/features/GotoDefinition.java`**

```java
package ide.features;

import ide.analyzer.AnalysisResult;
import ide.analyzer.SemanticAnalyzer;
import ide.analyzer.Symbol;
import ide.lexer.Lexer;
import ide.lexer.Token;
import ide.lexer.TokenType;
import ide.parser.Parser;
import ide.source.Range;
import ide.source.SourceText;

import java.util.Optional;

/**
 * 정의로 이동(IDE 레이어). 커서 위치의 식별자를 찾아, 그 심볼의 정의 위치를 반환한다.
 *
 * <p>honest slice: 커서 토큰 → 이름 → 심볼 정의 Range. 없으면 empty.
 * 크로스파일/오버로드 해석은 확장 포인트(주석).
 */
public final class GotoDefinition {

    public Optional<Range> definitionAt(String source, int offset) {
        SourceText text = new SourceText(source);

        // 1) 커서가 놓인 식별자 토큰을 찾는다.
        Token target = null;
        for (Token t : new Lexer(text).tokenize()) {
            if (t.type() == TokenType.IDENTIFIER && t.range().contains(offset)) {
                target = t;
                break;
            }
        }
        if (target == null) {
            return Optional.empty();
        }

        // 2) 분석 후 심볼 인덱스에서 정의를 찾는다.
        AnalysisResult result = new SemanticAnalyzer()
                .analyze(new Parser(text).parseStatements());
        Symbol symbol = new SymbolIndex(result.rootScope()).lookup(target.text());
        return symbol == null ? Optional.empty() : Optional.of(symbol.definedAt());
    }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
