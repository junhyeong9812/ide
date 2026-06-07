package ide.diagnostic;

import ide.source.Range;

/**
 * 하나의 문제 보고. 렉서/파서/의미분석 어디서든 같은 모양으로 만든다.
 *
 * <p>공개 계약(동결): severity + message + range(어디서) + code(분류 키, nullable 허용).
 * range 가 있으므로 에디터는 정확히 그 구간에 밑줄을 그을 수 있다.
 */
public record Diagnostic(Severity severity, String message, Range range, String code) {

    @Override
    public String toString() {
        return severity + " " + range + " " + message + (code != null ? " [" + code + "]" : "");
    }
}
