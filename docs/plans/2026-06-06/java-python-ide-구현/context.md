# context.md — java_ide / python_ide 구현

## 작업 기준 (확정)
- 대상 경로: `/home/jun/project/ide/{java_ide, python_ide}`
- 기준 소스: 양 디렉토리의 `README.md`(로드맵). 이를 headless·구조중심·fine페이즈로 재구성.
- 산출물 유형: 코드(검증본) + reference 아카이브 + 따라치기 phase 문서 + skeleton 리셋.
- 검증 방식: `./gradlew test`(Java) / `python -m pytest`(Python) 페이즈 게이트 + 최종 회귀 + codex.

## 금지 영역 (절대 변경 금지)
- `/home/jun/project/ide/.idea/**`
- 시스템 전역: `~/.sdkman/**`, `~/.claude/**`, `~/.nvm/**`
- 양 `README.md` 기존 내용(로드맵 원문 보존)

## 컨벤션
### Java
- 순수 Java 25 (Kotlin 금지). 패키지 루트 `ide`. 하위: `ide.source`, `ide.diagnostic`, `ide.lexer`, `ide.parser`, `ide.parser.ast`, `ide.analyzer`, `ide.features`, `ide.session`.
- 불변 위주(record 적극 활용 — Position/Range/Token/Diagnostic 등). enum으로 TokenType/Severity/SymbolKind.
- 테스트: JUnit 6.1.0 Jupiter (`@Test`, `assertEquals`, `assertThrows`). 파일명 `XxxTest.java`, `src/test/java/ide/...`.
- compiler 레이어(lexer/parser/analyzer)와 IDE 레이어(features/session) 분리(codex 지적). autocomplete를 parser 안에 넣지 않는다.

### Python
- 순수 Python 3.12. 패키지 루트 `ide`. 하위: `ide/source.py`, `ide/diagnostic.py`, `ide/lexer/`, `ide/parser/`, `ide/analyzer/`, `ide/features/`, `ide/session.py`.
- `@dataclass`(frozen 위주), `enum.Enum`, 타입힌트 필수(3.12 문법: `list[X]`, `X | None`).
- 테스트: pytest. `tests/test_xxx.py`, 함수 `test_...`, `assert`, `pytest.raises`.
- Java와 동일 페이즈 책임. 언어 고유부만 분기.

## honest slice 규칙 (codex 최대 리스크 대응)
- 각 페이즈 구현은 하드코딩 반환/장식용 메서드 금지.
- 미구현 세부는 `// TODO(phase-N): ...` / `# TODO(phase-N): ...` 주석 + 알고리즘 설명으로 남기되, 그 페이즈의 honest slice 경로는 실제 데이터가 흐르게.
- malformed input 테스트 포함(golden-path bias 방지).

## 주석 정책
- 구현 중에는 최소 주석. 각 페이즈 게이트 통과 후, phase 문서 전사 시 "왜/세부 알고리즘" 주석을 충실히 추가(따라치는 사람이 이해하도록).

## 게이트 추적
- checklist.md "페이즈 게이트" 표로 추적. 2회 실패 시 사용자 보고.
