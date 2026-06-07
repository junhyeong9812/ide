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
