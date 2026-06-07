# java Phase 02 — 진단 모델

> **honest slice**: 진단을 모아 위치(offset)순으로 정렬해 돌려준다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/diagnostic/DiagnosticTest.java`**

```java
package ide.diagnostic;

import ide.source.Position;
import ide.source.Range;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Phase 2 — 진단 모델의 honest slice 검증.
 * honest slice: collector 에 순서 섞어 add 해도 위치(offset) 순으로 정렬되어 나온다.
 */
class DiagnosticTest {

    private Range rangeAt(int offset) {
        Position p = new Position(1, offset + 1, offset);
        Position e = new Position(1, offset + 2, offset + 1);
        return new Range(p, e);
    }

    @Test
    void collectsAndSortsByPosition() {
        DiagnosticCollector c = new DiagnosticCollector();
        c.report(new Diagnostic(Severity.WARNING, "later", rangeAt(5), "W001"));
        c.report(new Diagnostic(Severity.ERROR, "earlier", rangeAt(1), "E001"));

        List<Diagnostic> all = c.diagnostics();
        assertEquals(2, all.size());
        assertEquals("earlier", all.get(0).message()); // offset 1 이 먼저
        assertEquals("later", all.get(1).message());
    }

    @Test
    void severityIsCarried() {
        Diagnostic d = new Diagnostic(Severity.ERROR, "undefined name 'x'", rangeAt(0), "E_UNDEF");
        assertEquals(Severity.ERROR, d.severity());
        assertEquals("E_UNDEF", d.code());
    }

    @Test
    void emptyByDefault() {
        assertEquals(0, new DiagnosticCollector().diagnostics().size());
    }
}
```

## 2. Green — 구현 추가

**`src/main/java/ide/diagnostic/Severity.java`**

```java
package ide.diagnostic;

/** 진단 심각도. 에디터가 빨강/노랑/파랑 밑줄 등으로 구분 표시한다. */
public enum Severity {
    ERROR,
    WARNING,
    INFO
}
```

**`src/main/java/ide/diagnostic/Diagnostic.java`**

```java
package ide.diagnostic;

import ide.source.Range;

/**
 * 하나의 문제 보고. 렉서/파서/의미분석 어디서든 같은 모양으로 만든다.
 *
 * <p>공개 계약(동결): severity + message + range(어디서) + code(분류 키, nullable 허용).
 * range 가 있으므로 에디터는 정확히 그 구간에 밑줄을 그을 수 있다.
 */
public record Diagnostic(Severity severity, String message, Range range, String code) {

    @Override
    public String toString() {
        return severity + " " + range + " " + message + (code != null ? " [" + code + "]" : "");
    }
}
```

**`src/main/java/ide/diagnostic/DiagnosticCollector.java`**

```java
package ide.diagnostic;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * 진단을 모으고, 위치 순서로 정렬해 돌려준다.
 *
 * <p>왜 정렬: 분석 단계는 AST 순회 순서대로 진단을 만들지만, 에디터는 "문서 위→아래" 순으로
 * 보여줘야 자연스럽다. 그래서 retrieve 시 start offset 기준으로 정렬한다(honest slice).
 */
public final class DiagnosticCollector {

    private final List<Diagnostic> items = new ArrayList<>();

    public void report(Diagnostic d) {
        items.add(d);
    }

    /** 위치(start offset) 오름차순으로 정렬된 사본을 반환. */
    public List<Diagnostic> diagnostics() {
        List<Diagnostic> sorted = new ArrayList<>(items);
        sorted.sort(Comparator.comparingInt(d -> d.range().start().offset()));
        return sorted;
    }

    public boolean isEmpty() {
        return items.isEmpty();
    }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
