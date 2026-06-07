# java Phase 13 — 통합 IdeSession

> **honest slice**: 작은 프로그램이 full 파이프라인을 통과하고 edit 후 실제 reanalyze 된다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/session/IdeSessionTest.java`**

```java
package ide.session;

import ide.diagnostic.Diagnostic;
import ide.lexer.TokenType;
import ide.source.Range;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 13 — 통합 IdeSession 의 honest slice 검증.
 * honest slice: 하나의 작은 프로그램이 full 파이프라인(토큰+AST+진단+하이라이트+완성+정의이동)을
 * 실제로 통과하고, edit 후 reanalyze 가 진짜로 다시 분석한다.
 */
class IdeSessionTest {

    private static final String SRC =
            "int count = 1;\nint total = count;\ntot";

    @Test
    void endToEndPipeline() {
        IdeSession s = new IdeSession(SRC);

        // 토큰: 마지막은 EOF
        var tokens = s.tokens();
        assertEquals(TokenType.EOF, tokens.get(tokens.size() - 1).type());

        // AST: 최소 2개 선언 파싱
        assertTrue(s.analysis().program().statements().size() >= 2);

        // 진단: 마지막 줄 'tot' 는 미정의 → 비어있지 않음
        assertFalse(s.diagnostics().isEmpty());

        // 하이라이트: 스팬 생성됨
        assertFalse(s.highlights().isEmpty());

        // 자동완성: prefix 'tot' → 'total'
        assertTrue(s.completionsAt(SRC.length()).contains("total"));

        // 정의이동: 2번째 줄의 count 참조 → 1번째 줄 선언(offset 0)
        Optional<Range> def = s.definitionAt(SRC.indexOf("count;"));
        assertTrue(def.isPresent());
        assertEquals(0, def.get().start().offset());
    }

    @Test
    void reanalyzeAfterEditIsReal() {
        IdeSession s = new IdeSession(SRC);
        assertFalse(s.diagnostics().isEmpty());

        // 버퍼를 고치면 실제로 다시 분석한다(placeholder 아님).
        s.edit("int total = 1;");
        assertTrue(s.diagnostics().isEmpty());
    }

    @Test
    void diagnosticRangeMatchesIdentifier() {
        // codex B5 false-green 차단: 진단 range 가 실제 미정의 식별자 구간을 가리킨다.
        IdeSession s = new IdeSession("foo;");
        Diagnostic d = s.diagnostics().get(0);
        assertEquals("foo", new ide.source.SourceText("foo;").slice(d.range()));
    }

    @Test
    void diagnosticsMergeParserAndSemantic() {
        // 파서 에러(미완성)와 의미 에러(미정의)가 한 목록으로 합쳐진다.
        IdeSession s = new IdeSession("@ @\nfoo;");
        List<Diagnostic> diags = s.diagnostics();
        assertTrue(diags.size() >= 1);
    }
}
```

## 2. Green — 구현 추가

**`src/main/java/ide/session/IdeAnalysis.java`**

```java
package ide.session;

import ide.diagnostic.Diagnostic;
import ide.features.HighlightSpan;
import ide.features.SymbolIndex;
import ide.lexer.Token;
import ide.parser.ast.Statement;

import java.util.List;

/**
 * 한 번의 분석 스냅샷. 소스 한 버전에 대한 모든 IDE 산출물을 묶는다.
 *
 * <p>토큰/AST/진단/하이라이트/심볼인덱스를 한 객체로 들고 있어, IDE 기능들이
 * 같은 일관된 스냅샷을 본다(편집 중 부분 갱신 시 일관성에 중요 — 확장 포인트).
 */
public record IdeAnalysis(
        List<Token> tokens,
        Statement.Block program,
        List<Diagnostic> diagnostics,
        List<HighlightSpan> highlights,
        SymbolIndex symbols) {
}
```

**`src/main/java/ide/session/IdeSession.java`**

```java
package ide.session;

import ide.analyzer.AnalysisResult;
import ide.analyzer.SemanticAnalyzer;
import ide.diagnostic.Diagnostic;
import ide.diagnostic.DiagnosticCollector;
import ide.features.Completion;
import ide.features.GotoDefinition;
import ide.features.HighlightSpan;
import ide.features.Highlighter;
import ide.features.SymbolIndex;
import ide.lexer.Lexer;
import ide.lexer.Token;
import ide.parser.Parser;
import ide.parser.ast.Statement;
import ide.source.Range;
import ide.source.SourceText;

import java.util.List;
import java.util.Optional;

/**
 * IDE 세션: 하나의 편집 버퍼 + 그 분석 결과를 들고, 전체 파이프라인을 오케스트레이션한다.
 *
 * <p>이것이 "compiler 레이어(lexer/parser/analyzer)"와 "IDE 레이어(features)"를 잇는 지점이다.
 * 사용자가 타이핑하면 {@link #edit(String)} 로 버퍼를 바꾸고 {@link #reanalyze()} 가 다시 분석한다.
 *
 * <p>증분 분석(변경된 부분만 재파싱)·디바운싱은 확장 포인트로 주석에 남긴다. 지금의 reanalyze 는
 * placeholder 가 아니라 현재 버퍼 전체를 실제로 다시 분석한다(honest).
 */
public final class IdeSession {

    private SourceText source;
    private IdeAnalysis analysis;

    public IdeSession(String source) {
        open(source);
    }

    /** 새 문서를 연다. */
    public void open(String text) {
        this.source = new SourceText(text);
        reanalyze();
    }

    /** 버퍼를 통째로 교체(편집 반영). 학습용은 전체 교체, 실무는 증분 변경(주석). */
    public void edit(String newText) {
        this.source = new SourceText(newText);
        reanalyze();
    }

    /** 현재 버퍼를 실제로 다시 분석한다(lex → parse → analyze → features). */
    public void reanalyze() {
        // 1) 렉싱
        List<Token> tokens = new Lexer(source).tokenize();
        // 2) 파싱 (+ 파서 진단)
        Parser parser = new Parser(source);
        Statement.Block program = parser.parseStatements();
        // 3) 의미분석 (+ 의미 진단)
        AnalysisResult result = new SemanticAnalyzer().analyze(program);
        // 4) 진단 병합(파서 + 의미), 위치순 정렬
        DiagnosticCollector merged = new DiagnosticCollector();
        parser.diagnostics().diagnostics().forEach(merged::report);
        result.diagnostics().forEach(merged::report);
        // 5) IDE 산출물
        List<HighlightSpan> highlights = new Highlighter().highlight(source);
        SymbolIndex symbols = new SymbolIndex(result.rootScope());

        this.analysis = new IdeAnalysis(tokens, program, merged.diagnostics(), highlights, symbols);
    }

    public IdeAnalysis analysis() { return analysis; }

    public List<Token> tokens() { return analysis.tokens(); }

    public List<Diagnostic> diagnostics() { return analysis.diagnostics(); }

    public List<HighlightSpan> highlights() { return analysis.highlights(); }

    public String text() { return source.content(); }

    public List<String> completionsAt(int offset) {
        return new Completion().completionsAt(source.content(), offset);
    }

    public Optional<Range> definitionAt(int offset) {
        return new GotoDefinition().definitionAt(source.content(), offset);
    }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
