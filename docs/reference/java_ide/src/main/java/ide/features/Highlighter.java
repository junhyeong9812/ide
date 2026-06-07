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
