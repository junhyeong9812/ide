# learned.md — java_ide / python_ide 학습용 IDE 구현

## 0. 요약
IDE frontend 파이프라인(소스→토큰→AST→의미분석→IDE기능)을 Java 25/Gradle 9.1/JUnit 6.1 과
Python 3.12/pytest 로 1:1 미러링 구현. 14 페이즈, honest slice 원칙. 최종 **Java 58 + Python 61 = 119 tests green**.
완성본은 `docs/reference/`, 따라치기 문서는 `docs/phases/`, 스켈레톤은 `java_ide`·`python_ide`.

## 1. 사용된 라이브러리/도구
| 이름 | 버전 | 용도 | 선택 이유 |
|------|------|------|-----------|
| Gradle | 9.1.0 (wrapper) | Java 빌드/테스트 | Java 25 공식 지원은 9.1+ (8.x 불가) |
| Java toolchain | 25 (temurin) | 컴파일/실행 | 사용자 요구. record/sealed/switch 패턴 활용 |
| JUnit | 6.1.0 (junit-bom) | Java 테스트 | 최신 GA. Jupiter `@Test`/`assertEquals`/`assertThrows`/`assertInstanceOf` |
| Python | 3.12.7 | Python 구현 | 사용자 요구. `X | None`, `list[X]`, `@dataclass(frozen=True)` |
| pytest | 9.0.2 | Python 테스트 | `assert` 기반, `pythonpath=["."]` |
| codex (GPT) | 0.137.0 | 모델 교차검증 | 방향/계획/테스트 second opinion |

## 2. 핵심 함수/메서드
- `SourceText.positionAt(offset)` / `position_at`: line-start 표 + 이진탐색으로 offset→Position. 왕복 항등이 honest slice.
- `Lexer.tokenize()`: EOF까지 토큰 수집. Java는 공백 무시, Python은 `_handle_line_start` 로 INDENT/DEDENT 스택 처리.
- `Parser.parsePrecedence(minPrec)`: Pratt 우선순위 등반. 좌결합 위해 우변을 `prec+1` 재귀.
- `Parser.synchronize()`: 에러 복구. Java=`;`/`}`까지, Python=`NEWLINE`/`DEDENT`까지 skip.
- `Scope.lookup(name)`: parent 체인 순회(렉시컬 스코프/섀도잉).
- `SemanticAnalyzer.analyze`: AST 순회하며 스코프 구축 + 미정의 진단(switch/isinstance 분기).
- `IdeSession.reanalyze()`: lex→parse→analyze→features 전체 재실행(placeholder 아님).

## 3. 어노테이션/데코레이터
- Java: `@Test`(JUnit), `@Override`. record/enum/sealed 는 언어 기능(어노테이션 아님).
- Python: `@dataclass(frozen=True)` — 불변 값 객체 + 자동 `__eq__`/`__init__`. `@staticmethod`. `@property`(diagnostics 게터).

## 4. 수정 전/후 (반복 빌드한 파일)
- Java `Lexer.java`: Phase4 코어 → Phase5에서 `case '/': scanSlashOrComment` + `case '@': AT` 추가(주석 trivia/어노테이션).
- Java `Parser.java`: Phase7 표현식 → Phase8에서 문장/선언 섹션 + `expect()` 진단 보고 + `primary` default 진단 추가.
- Python `lexer.py`: Phase4 flat → Phase5에서 `tokenize()` 를 들여쓰기 인지형으로 재작성(`_handle_line_start`/`_suite` 보조).
- Python `scope_analyzer.py`: Phase10 → Phase12에서 Assign 을 first-binding-wins 로(정의이동이 첫 도입 지점 가리키게).

## 5. 동작 구조 (데이터 흐름)
```
SourceText ──Lexer──▶ List<Token> ──Parser(트리비아 제외)──▶ AST(Block/Statement/Expression)
                                                              │
                                          SemanticAnalyzer ───▶ Scope 트리 + Diagnostics
                                                              │
   Highlighter(토큰)         SymbolIndex(스코프)        ◀──────┘
       │                          │
   HighlightSpan          Completion / GotoDefinition
       └──────────── IdeSession (오케스트레이션 + reanalyze) ───────────┘
```
- compiler 레이어(lexer/parser/analyzer)와 IDE 레이어(features/session) 분리 — codex 권고.

## 6. 디자인 패턴
- **재귀 하강 + Pratt 파싱**: 표현식 우선순위를 데이터(Precedence 표)로 분리.
- **Visitor / 패턴 매칭**: Java sealed `switch`(AstPrinter/SemanticAnalyzer), Python `isinstance` 분기.
- **에러 복구(패닉 모드 + 동기화 토큰)**: ErrorNode + synchronize → IDE는 깨진 코드도 분석.
- **Trivia 채널**: 주석을 토큰으로 보존하되 파서는 무시, 하이라이터는 사용.
- **공개 계약 동결**(Position/Range/Token/Diagnostic/AstNode): 후행 retro-edit 방지.
- **honest vertical slice**: 페이즈마다 진짜 동작 1개 이상(가짜 placeholder 금지).

## 7. 설정/컨벤션
- Java: 불변 위주 record, enum, sealed interface(+nested record). 패키지 `ide.{source,diagnostic,lexer,parser,analyzer,features,session}`.
- Python: frozen dataclass, Enum, 타입힌트. 패키지 `ide/{source,diagnostic,lexer,parser,analyzer,features,session}`.
- 공유 14 페이즈 스펙(master-plan §4)으로 drift 방지. half-open Range(end exclusive).

## 8. 테스트 관련 전부
- 프레임워크: JUnit 6.1.0 Jupiter / pytest 9.0.2.
- Assertion: `assertEquals/assertTrue/assertFalse/assertNull/assertSame/assertInstanceOf/assertThrows`(JUnit), `assert`/`pytest.raises`(pytest).
- 패턴: 페이즈별 test-first. honest slice 1개 + future pressure test(주석/EOF/멀티라인/INDENT/제네릭토큰/불완전코드).
- 레이아웃 토큰 대응: Python 테스트는 NEWLINE/INDENT/DEDENT 필터로 layout-tolerant.
- codex B5 보강(false-green 차단): 빈 소스=EOF, 에러 전/후 문장 보존, 진단 range가 식별자 구간과 일치.
- 게이트: `./gradlew test` / `python -m pytest`. 페이즈마다 통과 후 다음.

## 9. 새로 알게 된 것
- Gradle 9.1 부터 Java 25 daemon/toolchain 공식 지원(8.x는 불가) → wrapper 고정 필요.
- JUnit 최신은 5가 아니라 **6.1.0**(2026-05), junit-bom 으로 관리.
- Python INDENT/DEDENT는 렉서가 줄 시작 들여쓰기를 스택과 비교해 발행하며, 괄호 깊이로 묵시적 줄 연결을 끈다.
- Java 제네릭 `<>`는 렉서가 단일 LT/GT로 발행하고 파서가 문맥 해석(>>로 합치지 않음).
- 빈 Java 컴파일 단위(package 선언만)도 컴파일된다 → 스켈레톤 placeholder가 green 유지 가능.

## 10. 더 공부할 것
- 증분 파싱/재분석(현재는 전체 재분석), 디바운싱.
- Java 오버로딩 해석·접근제어·flow 분석, Python 타입힌트 기반 검사.
- f-string 중첩 렉싱, 텍스트 블록, 스코프-위치 정밀 자동완성(커서 스코프 한정).

## 11. 모델 교차 검증 기록 (codex)
| 단계 | codex 핵심 지적 | 반영 |
|------|----------------|------|
| B1.6 방향 | GUI 제외 시 "engine"으로 명명 + session 추상화; honest slice 강제; 인프라 페이즈 선행; reference 아카이브 | 전부 채택 |
| B3 plan | 인터리빙 진행; 공개계약 조기 동결; toy subset 명시; phase12 좁힘; 문서 Red→Green→Gate; reference 실행가능 | 10/11 채택(전사 패치화만 기각) |
| B5 test | false-green 위험(end-to-end 느슨, 완성/goto 스코프 무시, 하이라이트 카테고리만); 경계값/복구 전후/range 일관성 | 핵심 3종 보강 테스트 추가 |
- 보안 게이트: 모든 codex 호출 전 시크릿/PII 패턴 스캔 매칭 0건(계획/코드 설명만 전송).
