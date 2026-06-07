package ide.analyzer;

import ide.diagnostic.Diagnostic;

import java.util.List;

/**
 * 의미분석 산출물: 루트 스코프(심볼 트리) + 진단 목록.
 * IDE 기능(자동완성/정의이동/에러표시)이 이 결과를 소비한다.
 */
public record AnalysisResult(Scope rootScope, List<Diagnostic> diagnostics) {
}
