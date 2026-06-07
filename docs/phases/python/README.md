# python 페이즈 문서 (따라치기용)

각 페이즈는 **Red(테스트 먼저) → Green(구현) → Gate(검증)** 순서다. `_archive` 가 아닌 빈 스켈레톤에 직접 타이핑하고, 막히면 `docs/reference/python_ide` 의 완성본과 대조한다.

| # | 페이즈 | 게이트 |
|---|--------|--------|
| 00 | [스켈레톤 / 테스트 하네스](phase-00-skeleton.md) | `python -m pytest` |
| 01 | [소스 모델](phase-01-source-model.md) | `python -m pytest` |
| 02 | [진단 모델](phase-02-diagnostics.md) | `python -m pytest` |
| 03 | [토큰](phase-03-token.md) | `python -m pytest` |
| 04 | [렉서 코어](phase-04-lexer-core.md) | `python -m pytest` |
| 05 | [렉서 언어고유 (INDENT/DEDENT)](phase-05-lexer-indent.md) | `python -m pytest` |
| 06 | [AST 노드 + 순회](phase-06-ast.md) | `python -m pytest` |
| 07 | [파서 표현식 (Pratt)](phase-07-parser-expression.md) | `python -m pytest` |
| 08 | [파서 문장/선언 + 에러 복구](phase-08-parser-statement.md) | `python -m pytest` |
| 09 | [심볼테이블 / 스코프 (LEGB)](phase-09-symbol-table.md) | `python -m pytest` |
| 10 | [의미분석 (미정의 이름)](phase-10-semantic.md) | `python -m pytest` |
| 11 | [구문 하이라이팅](phase-11-highlight.md) | `python -m pytest` |
| 12 | [자동완성 + 정의이동](phase-12-features.md) | `python -m pytest` |
| 13 | [통합 IdeSession](phase-13-session.md) | `python -m pytest` |
