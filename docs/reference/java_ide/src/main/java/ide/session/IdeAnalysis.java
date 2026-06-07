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
