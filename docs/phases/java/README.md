# java 페이즈 문서 (따라치기용)

각 페이즈는 **Red(테스트 먼저) → Green(구현) → Gate(검증)** 순서다. `_archive` 가 아닌 빈 스켈레톤에 직접 타이핑하고, 막히면 `docs/reference/java_ide` 의 완성본과 대조한다.

| # | 페이즈 | 게이트 |
|---|--------|--------|
| 00 | [스켈레톤 / 빌드 하네스](phase-00-skeleton.md) | `./gradlew test` |
| 01 | [소스 모델 (Position/Range/SourceText)](phase-01-source-model.md) | `./gradlew test` |
| 02 | [진단 모델](phase-02-diagnostics.md) | `./gradlew test` |
| 03 | [토큰 (TokenType/Token)](phase-03-token.md) | `./gradlew test` |
| 04 | [렉서 코어](phase-04-lexer-core.md) | `./gradlew test` |
| 05 | [렉서 언어고유 (주석/제네릭 <>/@)](phase-05-lexer-java-specific.md) | `./gradlew test` |
| 06 | [AST 노드 + 순회](phase-06-ast.md) | `./gradlew test` |
| 07 | [파서 표현식 (Pratt 우선순위)](phase-07-parser-expression.md) | `./gradlew test` |
| 08 | [파서 문장/선언 + 에러 복구](phase-08-parser-statement.md) | `./gradlew test` |
| 09 | [심볼테이블 / 스코프](phase-09-symbol-table.md) | `./gradlew test` |
| 10 | [의미분석 (미정의 이름 + 타입검사)](phase-10-semantic.md) | `./gradlew test` |
| 11 | [구문 하이라이팅](phase-11-highlight.md) | `./gradlew test` |
| 12 | [자동완성 + 정의이동 (지역변수)](phase-12-features.md) | `./gradlew test` |
| 13 | [통합 IdeSession](phase-13-session.md) | `./gradlew test` |
