package ide.features;

import ide.source.Range;

/**
 * 하이라이트 한 조각: 소스 구간 + 스타일 이름.
 * 에디터(GUI)는 style 이름을 색상으로 매핑한다(README 4-1 TOKEN_COLORS). 헤드리스에서는 문자열로 둔다.
 */
public record HighlightSpan(Range range, String style) {
}
