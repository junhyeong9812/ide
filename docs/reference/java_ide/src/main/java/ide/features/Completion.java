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
