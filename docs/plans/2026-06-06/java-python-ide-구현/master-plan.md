# master-plan.md — java_ide / python_ide 학습용 IDE 구현

> 대규모 기능 구현. 본 문서가 전체 범위·페이즈 경계·의존성·완료 조건의 단일 기준이다.
> research.md(방향성 확정)와 사용자 B2 결정(headless / fine 페이즈 / reference 아카이브 / Gradle9+JUnit6)을 반영한다.

---

## 1. 목표 & 산출물 최종 상태

IDE의 동작 원리(소스 텍스트 → 토큰 → AST → 의미분석 → IDE 기능)를 **순수 언어로 직접 구현**해 이해한다.

최종 디렉토리 상태:

```
/home/jun/project/ide/
├── java_ide/        # ← (최종) init skeleton: gradle wrapper + build 설정 + 빈 패키지 디렉토리 + README
├── python_ide/      # ← (최종) init skeleton: pyproject + pytest 설정 + 빈 패키지(__init__) + README
└── docs/
    ├── phases/                       # ★ 따라치기용 페이즈 문서 (핵심 산출물)
    │   ├── java/phase-00..13.md
    │   └── python/phase-00..13.md
    ├── reference/                    # ★ 검증 완료된 full reference (아카이브)
    │   ├── java_ide/                 #   빌드/테스트 통과한 전체 코드 사본
    │   └── python_ide/
    └── plans/2026-06-06/java-python-ide-구현/   # 오케스트레이션 산출물
        ├── research.md  master-plan.md  context.md  checklist.md  learned.md
```

**범위 결정 (사용자 승인):**
- 범위: **headless IDE frontend engine** (GUI 제외). 모든 IDE 기능은 문자열/리스트 출력 형태.
- 깊이: **구조 + honest vertical slice**. 각 페이즈는 컴파일/테스트가 통과하는 "진짜 동작 최소 경로" 1개 이상 + 나머지 세부 알고리즘은 **주석**으로.
- 페이즈: **fine-grained 14개(0~13)**, 양 언어 공유 스펙으로 미러링.
- 빌드: Java = **Gradle 9.x wrapper + JUnit 6.1.0(junit-bom)**, JDK 25 toolchain. Python = **3.12 + pytest**.

---

## 2. 작업 흐름 (전체 프로세스) — ★ codex 검토 반영: 인터리빙 ★

"Java 전체 → Python 전체"는 공유 추상이 Java-shaped로 굳는 drift 위험(codex). **체크포인트 인터리빙**으로 변경:

```
[A] 양 언어 공유 페이즈 스펙 + 공개 계약 동결 (본 문서 §4, §4.1, §4.2)
        ↓
[B] 체크포인트 1 — Java 0~5 (인프라+렉서) → Python 0~5 (미러링). 양쪽 게이트 green.
        ↓  (여기서 source/token API drift를 먼저 잡음)
[C] 체크포인트 2 — Java 6~10 (AST+파서+의미) → Python 6~10. 양쪽 게이트 green.
        ↓
[D] 체크포인트 3 — Java 11~13 (기능+통합) → Python 11~13. 양쪽 게이트 green.
        ↓
[E] 최종 통합 검증: 양 언어 full build + 전체 테스트 + codex 테스트 검증(B5)
        ↓
[F] reference 아카이브: docs/reference/{java_ide,python_ide} 로 ★실행 가능한★ 프로젝트째 복사
        ↓
[G] phase 문서 전사: docs/phases/{java,python}/phase-NN.md (Red→Green→Gate 순서, 누락 없이)
        ↓
[H] java_ide/python_ide → init skeleton 리셋 (build 설정 + 빈 패키지 + README 유지, smoke green)
```

- **honest slice 원칙**(codex): 각 페이즈 코드는 장식용이 아니라, 파이프라인 데이터가 실제로 흐르는 최소 동작을 반드시 포함한다. 하드코딩 placeholder 반환 금지. (phase13 `reanalyze()`도 placeholder 아닌 **현재 버퍼 실제 재분석**; 증분 무효화만 주석.)
- **drift 방지**(codex): Java/Python은 §4 공유 스펙의 동일 페이즈 번호·동일 책임으로 구현. 언어 고유부(제네릭 vs INDENT/DEDENT 등)만 페이즈 내부에서 분기. 공개 계약(§4.1)은 phase 1~3에서 **동결**하고 이후 변경 금지(retro-edit 방지).
- **문서의 정직한 test-first**(codex): 각 phase 문서는 **Red(실패 테스트 + 예상 실패 메시지) → Green(구현 추가) → Gate(통과 명령/요약)** 3단 전사. 최종 repo와 reference는 green 유지, 문서가 red/green 전이를 트랜스크립트로 보존.
- **reference 실행성**(codex): docs/reference/ 는 코드 덤프가 아니라 그대로 빌드/실행되는 프로젝트로 보관 → 문서와 대조 가능.

---

## 3. 빌드/검증 환경

| 항목 | Java | Python |
|------|------|--------|
| 언어 버전 | Java 25 (toolchain, `/home/jun/.sdkman/.../25.0.1-tem`) | Python 3.12.7 |
| 빌드 | Gradle 9.x (wrapper로 고정; 현 시스템 8.14.4는 Java25 미지원) | pip / venv |
| 테스트 | JUnit 6.1.0 (junit-bom) | pytest |
| 게이트 명령 | `./gradlew test` | `python -m pytest` |
| 패키지 루트 | `src/main/java/ide`, `src/test/java/ide` | `python_ide/ide/`, `python_ide/tests/` |

> Gradle을 JDK25 위에서 직접 돌리려면 9.1+ 필요. wrapper의 `distributionUrl`을 9.x로 지정하면 최초 실행 시 자동 다운로드.

---

## 4. 공유 페이즈 스펙 (★ drift 방지 기준 — Java/Python 동일 책임)

각 페이즈: **(1) 테스트 먼저 작성 → (2) 구현(honest slice + 주석) → (3) 게이트 통과**.
"honest slice" = 그 페이즈에서 반드시 실제로 동작해야 하는 최소 행위.

| # | 페이즈 | 책임 | honest slice (실제 동작) | 주석 처리(세부) | 핵심 테스트 |
|---|--------|------|--------------------------|------------------|-------------|
| 0 | 스켈레톤/하네스 | 빌드·테스트 인프라 | 빈 프로젝트가 `gradlew test`/`pytest`로 smoke test 1개 통과 | - | smoke test green |
| 1 | 소스 모델 | SourcePosition/Range/SourceText | offset↔(line,col) 변환 실제 동작 | 멀티바이트/탭 폭 | 위치 변환 |
| 2 | 진단 모델 | Diagnostic/Severity/Collector | add + 위치순 정렬 retrieve 실제 동작 | quick-fix, 코드 | 정렬 진단 |
| 3 | 토큰 | TokenType enum, Token | Token 생성·동등성 실제 동작 | (lexer는 4) | token equals |
| 4 | 렉서 코어 | 식별자/숫자/문자열/연산자/EOF | 대표 스니펫 실제 토크나이즈 | escape, 진수 | `x = 10 + y` |
| 5 | 렉서 언어고유 | **Java**: 주석/숫자접미사/`@`/텍스트블록, `<` `>` 단일토큰 / **Python**: INDENT/DEDENT 스택, NEWLINE, 괄호 내 묵시적 결합 | Java: 주석 skip + 단일 `<>` 발행 / Python: INDENT/DEDENT 실제 발행 | 텍스트블록 본문/f-string 중첩, 탭혼용 | Java 어노테이션·제네릭 토큰 / Python def+if INDENT |
| 6 | AST 노드 | base/Expression/Statement/Declaration/TypeNode + Visitor | 노드 생성 + visitor 1회 순회 실제 동작 | 전 노드 종류 | 노드 트리 구성 |
| 7 | 파서 표현식 | Pratt/우선순위 | `1 + 2 * 3` 실제 트리(우선순위 반영) | 삼항/캐스팅/람다 | 우선순위 트리 |
| 8 | 파서 문장/선언 + 에러복구 | 변수/if/for/while/함수·클래스 선언, ParseErrorNode | 작은 프로그램 실제 파싱 + 에러 시 sync 1회 | switch/제네릭/데코레이터 | def/class 파싱 + 에러복구 |
| 9 | 심볼테이블 | Symbol/Scope/SymbolTable | scope 트리 + parent 체인 lookup 실제 동작 | 오버로딩/LEGB 전체 | 중첩 scope lookup |
| 10 | 의미분석 진단 | scope analyzer | **undefined name** 1건 실제 진단(범위 포함) | 미사용/재정의/타입검사 | undefined var 진단 |
| 11 | 하이라이트 | token→style | (range, style) 리스트 실제 생성 | 시맨틱 토큰 | keyword→style |
| 12 | 기능: 자동완성 + 정의이동 | completion / goto-def | 커서 scope의 심볼 목록 / 참조→정의 range 실제 반환 | 타입기반 멤버완성 | 완성 목록·goto range |
| 13 | 통합: IdeSession | 소스→lex→parse→analyze→결과 오케스트레이션 + reanalyze() 자리표시 | 작은 프로그램 full 파이프라인 실제 통과(토큰+AST+진단+완성+goto 동시 검증) | 증분/디바운싱 | end-to-end |

**언어별 고유 차이(스펙 동일, 구현만 분기):**
- Java: 정적타입·중괄호·제네릭 `<>`·접근제어·오버로딩 → 5,8,9,10에서 분기. 타입검사는 10에서 "주석+1 honest"로 최소화.
- Python: INDENT/DEDENT·동적타입·LEGB·f-string·컴프리헨션 → 5,8,9,10에서 분기.

**phase 12 좁히기(codex: too fat)**: honest slice를 **지역변수 자동완성 + 지역변수 정의이동**만으로 한정. 타입기반 멤버완성·크로스파일 goto는 주석. 깨진/불완전 코드에서도 동작 테스트 1개 포함.

### 4.1 공개 계약 동결 (★ phase 1~3에서 확정, 이후 변경 금지 — retro-edit 방지)

| 계약 | 필드/의미 (양 언어 동일) |
|------|--------------------------|
| `Position` | `line`(1-base), `column`(1-base), `offset`(0-base) — **세 필드 모두 지금 확정** |
| `Range` | `start`,`end` Position. **end는 exclusive**(half-open). 멀티라인 허용 |
| `SourceText` | line 시작 offset 테이블, `lineCount`, `slice(range)`, `positionAt(offset)`/`offsetAt(pos)` |
| `Token` | `type`(TokenType), `text`(lexeme), `range`. **comment는 별도 trivia 채널**(parser는 무시, highlighter는 사용). Python `NEWLINE/INDENT/DEDENT`, 양 언어 `EOF` 토큰 존재 |
| `Diagnostic` | `severity`(ERROR/WARNING/INFO), `message`, `range`, `code`(선택) |
| `AstNode` | `range` 보유, visitor accept, children 접근, **`ErrorNode`(불완전/복구) 지원** |

**future pressure tests(조기 도입)**: 주석 토큰, EOF 토큰, 멀티라인 range, Python INDENT/DEDENT, Java 제네릭처럼 보이는 `<>` 토큰열, 불완전 코드(`if x ==`) — phase 1~5 테스트에 작은 형태로 미리 넣어 후행 API 변경 압력을 선제 차단.

### 4.2 toy 언어 subset (★ 명시 — parser/semantic sprawl 방지)

구현 대상 문법을 아래로 **고정**한다. 그 외 구문은 주석으로만 설명.

- **공통 표현식**: 정수/문자열/불리언/식별자 리터럴, 이항 연산(`+ - * /` + 비교 `== < >`), 괄호 그룹, 함수호출 `f(a, b)`, 멤버접근 `a.b`.
- **Java 문장/선언 subset**: `int x = expr;` / `String s = "..";`(지역변수 선언), 할당 `x = expr;`, `if (cond) { } else { }`, `while (cond) { }`, 메서드 선언 `T name(params) { }`, 클래스 선언 `class Name { members }`. (제네릭/람다/switch/try = 주석)
- **Python 문장/선언 subset**: 할당 `x = expr`, `if cond:`/`else:`, `while cond:`, 함수 `def name(params):`, 클래스 `class Name:`. (컴프리헨션/데코레이터/try/with = 주석)
- **에러복구 sync 정책**(codex): Java = 다음 `;` 또는 `}` 까지 skip 후 ErrorNode. Python = 다음 `NEWLINE`/`DEDENT` 까지 skip 후 ErrorNode.
- **의미분석 honest 대상**: 미정의 이름(undefined name) 진단 1건. (Java는 추가로 "선언 타입 vs 리터럴" 1건만 honest, 나머지 표 항목은 주석.)

---

## 5. 페이즈 게이트 (5.8 규칙)

1. 각 페이즈 종료 시 **빌드 + 해당 페이즈 테스트 통과**해야 다음 페이즈 진입.
2. 게이트 명령: Java `./gradlew test` / Python `python -m pytest` (가벼운 명령으로 통과 처리 금지).
3. 동일 게이트 2회 실패 시 3번째 시도 전 사용자 보고.
4. 자동 롤백 금지(미커밋 신규 파일만 자동 정리 가능).
5. 최종 B5(전체 회귀 + codex 테스트 검증)는 [D]에서 1회.

---

## 6. 변경 대상 / 금지 영역

**생성/변경 대상:**
- `java_ide/**`, `python_ide/**` (코드·빌드·테스트·skeleton)
- `docs/phases/**`, `docs/reference/**`, `docs/plans/2026-06-06/**`

**금지 영역:**
- `/home/jun/project/ide/.idea/**` (IDE 설정 — 건드리지 않음)
- 양 `README.md`의 **기존 내용** — 로드맵 원문은 보존(필요 시 phase 문서에서 참조만).
- 시스템 전역(`~/.sdkman`, `~/.claude` 등).

---

## 7. Acceptance Criteria (완료 조건)

- [ ] java_ide: 페이즈 0~13 구현, `./gradlew test` 전체 green (JDK25/Gradle9/JUnit6).
- [ ] python_ide: 페이즈 0~13 구현, `pytest` 전체 green (3.12).
- [ ] 모든 페이즈가 honest slice 1개 이상 보유(가짜 placeholder 0건).
- [ ] 구현↔테스트 1:1 미러링(각 main 파일에 대응 test 존재).
- [ ] docs/phases/{java,python}/phase-NN.md 14×2 = 28개, test→구현→통합 순서로 코드 누락·`...생략` 0건.
- [ ] docs/reference/ 에 검증본 아카이브.
- [ ] java_ide/python_ide 가 init skeleton(빌드설정+빈 패키지+README)으로 리셋, skeleton 상태에서도 smoke test green.
- [ ] codex 테스트 검증(B5) 수행 + learned.md 기록.

---

## 8. 페이즈 간 의존성

- 0 → 1,2,3 (인프라). 3 → 4 → 5 (렉서). 1,2 는 이후 전 페이즈가 사용.
- 6 → 7 → 8 (파서, AST 선행). 8 → 9 → 10 (의미분석, AST 선행).
- 4,5 → 11 (하이라이트는 토큰 기반). 9,10 → 12 (기능은 심볼 기반). 전부 → 13 (통합).
- Java 전체 완료 → Python 미러링(스펙 동일).

## 9. 리스크 & 대응
| 리스크 | 대응 |
|--------|------|
| Gradle9 wrapper 다운로드 실패(네트워크) | 사용자에 보고, 오프라인 시 8.x+release toolchain 우회 검토 |
| JDK25 toolchain 미탐지 | `org.gradle.java.installations.auto-detect`/명시 경로 |
| skeleton이 가짜 동작(codex 최대 리스크) | honest slice 강제(§4), 통합 페이즈에서 end-to-end 검증 |
| Java/Python drift | §4 공유 스펙 기준, 페이즈 번호·책임 고정 |
| 전사 누락 | 페이즈=구현단위=문서단위 1:1, checklist로 추적 |
| reference 유실 | reset 전 [E] 아카이브 게이트 |

## 10. codex 검토 결과 (B3 plan 검토)

호출: `codex exec` plan 검토. 보안 스캔 매칭 0건(계획 텍스트만 전송).

| # | codex 지적 | 결정 | 반영 위치 |
|---|-----------|------|----------|
| 1 | "Java 전체→Python 전체"는 drift 위험, 체크포인트 인터리빙 권장 | **채택** | §2 [B][C][D] 인터리빙 |
| 2 | Position/Range/Token/Diagnostic/AstNode 공개 계약 조기 동결 + future pressure tests | **채택** | §4.1 |
| 3 | toy 언어 subset 명시, 에러복구 sync 정책 정의 | **채택** | §4.2 |
| 4 | phase 12(완성+goto) too fat → 좁히기/분할 | **채택(좁힘)** | §4 phase12 = 지역변수 한정 |
| 5 | phase 8(문장/선언+복구) too fat | **부분채택** | §4.2 subset으로 문법 축소 + 복구 minimal honest |
| 6 | 문서 test-first 정직성: Red→Green→Gate 트랜스크립트 | **채택** | §2 문서 형식 |
| 7 | reanalyze() placeholder가 honest-slice 규칙과 모순 | **채택** | §2: 실제 재분석으로 |
| 8 | reference는 실행 가능 프로젝트로 보관 | **채택** | §2 [F], §1 구조 |
| 9 | autocomplete/goto를 깨진 코드에서도 테스트 | **채택** | §4 phase12 노트 |
| 10 | 전사 비용 큼 → 스냅샷/패치 고려 | **기각(사용자 요구)** | 사용자가 "누락없는 마크다운 전사" 명시 → reference 아카이브가 스냅샷 역할 겸함 |
| 11 | Java25+Gradle9+JUnit6 버전 존재/호환 사전 검증 | **채택** | phase 0 게이트가 곧 검증 |

기각/보류: #10만. 나머지 전부 본문 반영.
