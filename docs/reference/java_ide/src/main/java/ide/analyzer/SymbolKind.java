package ide.analyzer;

/** 심볼의 종류. Java 의 정적 구조를 반영한다. */
public enum SymbolKind {
    VARIABLE,
    PARAMETER,
    FIELD,
    METHOD,
    CLASS,
    PACKAGE
}
