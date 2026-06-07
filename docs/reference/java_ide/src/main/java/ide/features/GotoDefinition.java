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
