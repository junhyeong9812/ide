package ide.lexer;

import java.util.Set;

/**
 * 토큰의 종류.
 *
 * <p>설계 결정: 키워드는 종류마다 enum 상수를 만들지 않고 {@link #KEYWORD} 하나로 두고
 * 실제 단어(text)는 Token 이 들고 있다(README 의 "KEYWORD:public" 표기와 일치). 이렇게 하면
 * 키워드를 추가해도 enum 이 폭발하지 않는다.
 *
 * <p>제네릭 난관(README): {@code <}, {@code >} 는 렉서에서 구분하지 않고 항상 단일 토큰
 * {@link #LT}/{@link #GT} 로 발행한다. "제네릭인지 비교인지"는 파서가 문맥으로 결정한다.
 */
public enum TokenType {
    // 단어류
    IDENTIFIER,
    KEYWORD,

    // 리터럴
    NUMBER,   // 42, 0xFF, 3.14, 100_000 (세부 진법/접미사는 Lexer phase 4~5에서)
    STRING,   // "hello", 텍스트 블록 """..."""
    CHAR,     // 'a'

    // 연산자
    PLUS, MINUS, STAR, SLASH, PERCENT,
    ASSIGN,            // =
    EQ, NEQ,           // == !=
    LT, GT, LE, GE,    // < > <= >=  (LT/GT 는 제네릭에도 쓰임 — 파서가 해석)
    AND, OR, NOT,      // && || !

    // 구분자
    LPAREN, RPAREN,    // ( )
    LBRACE, RBRACE,    // { }
    LBRACKET, RBRACKET,// [ ]
    SEMICOLON, COMMA, DOT,
    AT,                // @ (어노테이션)

    // 트리비아/특수
    COMMENT,           // // ... , /* ... */  (파서는 무시, 하이라이터는 사용)
    EOF,               // 입력 끝
    ERROR;             // 알 수 없는 문자(에러 복구용)

    /** Java 키워드 집합(toy subset + README 목록 일부). */
    private static final Set<String> KEYWORDS = Set.of(
            "public", "private", "protected", "static", "final", "abstract",
            "class", "interface", "extends", "implements", "enum", "record",
            "void", "int", "long", "double", "float", "boolean", "char", "byte", "short",
            "if", "else", "for", "while", "do", "switch", "case", "break", "continue",
            "return", "new", "this", "super", "try", "catch", "finally", "throw", "throws",
            "import", "package", "instanceof", "true", "false", "null", "var"
    );

    /** 식별자처럼 생긴 단어가 키워드면 KEYWORD, 아니면 IDENTIFIER 로 분류. */
    public static TokenType classifyWord(String word) {
        return KEYWORDS.contains(word) ? KEYWORD : IDENTIFIER;
    }
}
