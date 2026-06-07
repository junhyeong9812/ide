package ide.analyzer;

import ide.source.Range;

/**
 * 이름 하나에 대한 정적 정보. "정의로 이동"·"자동완성"·"미정의 검사"의 단위.
 *
 * <p>학습 범위에서는 name + kind + definedAt(정의 위치)만 담는다.
 * 실제 IDE 는 여기에 타입 정보·수식어·오버로드 시그니처 등을 더 붙인다(주석 참고).
 */
public record Symbol(String name, SymbolKind kind, Range definedAt) {
    // NOTE(확장): MethodSymbol(파라미터 타입/반환 타입), ClassSymbol(상위클래스/멤버맵) 등으로
    // 세분화하면 오버로딩 해석·접근 제어 검사를 붙일 수 있다.
}
