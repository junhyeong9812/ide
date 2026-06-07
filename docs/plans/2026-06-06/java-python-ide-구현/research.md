# research.md — java_ide / python_ide 학습용 IDE 구현

## 0. 작업 정보
- 작업명: java-python-ide-구현
- 날짜: 2026-06-06
- 유형: 기능 구현 (4.B 파이프라인)
- 규모: 대규모 (두 언어 IDE 골격 구현 + 테스트 미러링 + 빌드 검증 + phase 문서화)
- 대상 경로: `/home/jun/project/ide/{java_ide, python_ide}`
- 목표: IDE의 동작 방식·원리(Lexer→Parser→AST→Semantic→IDE features 파이프라인)를 직접 만들어 이해. 최종적으로 따라치며 학습 가능한 phase 마크다운 문서 산출.

## 1. Claude 분석

### 1.1 읽은 파일
- `/home/jun/project/ide/java_ide/README.md` (526줄) — Java IDE 로드맵 Phase 1~5 상세.
- `/home/jun/project/ide/python_ide/README.md` (381줄) — Python IDE 로드맵 Phase 1~5 상세.
- 환경: JDK 21(기본)/25.0.1-tem(SDKMAN), Gradle 8.14.4, Python 3.12.7, codex 0.137.0.

### 1.2 코드 구조 요약 (README가 정의한 목표 구조)
- 공통 파이프라인: **Lexer → Parser(재귀하강) → AST → Semantic(심볼테이블/스코프/타입검사) → IDE features(하이라이트/진단/자동완성/정의이동)**.
- Java 고유: 정적 타입, 중괄호 블록, 제네릭 `<>` vs 비교연산자 구분, 오버로딩 해석, 접근제어.
- Python 고유: INDENT/DEDENT, 동적 타입, LEGB 스코프, f-string, 컴프리헨션/데코레이터.
- README는 GUI(Swing/JavaFX/tkinter/web)와 성능최적화(증분파싱/디바운싱)까지 포함하나, 사용자 요구는 "완전구현이 아니라 전체 흐름 구조 이해, 세부는 주석".

### 1.3 모호한 지점 (B2에서 사용자 확인 필요)
1. GUI 포함 여부 — headless engine으로 한정할지.
2. 페이즈 granularity — coarse(4~5) vs fine(~12-14).
3. reset 후 verified reference 보관 위치.
4. 빌드 도구 버전 — Gradle 9.x + JUnit 6 (최신) vs 튜토리얼 관행(JUnit 5).

### 1.4 잠정 방향성
- **headless "IDE frontend engine"** (GUI 제외, 순수 언어 + 테스트 가능 + 컴파일 검증).
- 양 언어 **공유 페이즈 스펙**을 먼저 확정 → 1:1 미러링 구현 → 빌드/테스트 통과 → phase 문서 전사 → java_ide/python_ide를 init skeleton으로 리셋(reference는 아카이브).
- 모든 페이즈에 "honest vertical slice"(진짜 동작하는 최소 경로) 1개 이상 + 나머지 알고리즘은 주석.

## 2. 외부 큐레이션 통합

### 2.1 Claude WebSearch (사람 큐레이션)
- **Gradle 9.1.0 (2025-09-18)**: Java 25 공식 지원(daemon + toolchain). 8.x는 Java 25 미지원 → wrapper로 9.1+ 고정.
  - 출처: [Gradle 9.1.0 Release Notes](https://docs.gradle.org/9.1.0/release-notes.html), [Compatibility Matrix](https://docs.gradle.org/current/userguide/compatibility.html), [Support Java 25 on Gradle 8 #35111](https://github.com/gradle/gradle/issues/35111)
- **JUnit 6.1.0 (2026-05-19)**: 최신 GA. Platform/Jupiter/Vintage 6.1.0. junit-bom으로 관리. Java 17+ baseline → Java 25 OK.
  - 출처: [JUnit 6.1.0 Release Notes](https://docs.junit.org/6.1.0/release-notes.html), [junit-bom (mvnrepository)](https://mvnrepository.com/artifact/org.junit/junit-bom)
- Python: 환경 3.12.7. (3.13/3.14 존재하나 사용자 요청 + 설치 버전이 3.12 → 3.12 사용.)

### 2.2 codex 외부 큐레이션 / 모델 교차 검증 (다른 LLM 신호원)
codex(GPT) 핵심 지적:
1. GUI 제외 = phase1엔 적절. 단 "IDE frontend engine"으로 명명 + 얇은 document/session 추상화 추가 권장.
2. **최대 리스크**: skeleton이 컴파일은 되나 "가짜 동작"을 가르침. → 모든 페이즈에 honest vertical slice 강제(Lexer는 진짜 토크나이즈, Parser는 진짜 최소 AST, Semantic은 진짜 undefined-name 진단 1개, completion은 진짜 scope 심볼, goto-def는 진짜 source span).
3. 페이즈를 Lexer/Parser/Semantic/Features 1:1은 too coarse → 인프라 페이즈(position/range/diagnostics model/analysis session) 선행 추가, ~15 페이즈.
4. blind spots: incrementality 자리표시 API, source range 조기, 에러복구 ParseErrorNode, compiler↔IDE 레이어 분리, malformed input 테스트, 양 언어 스펙 선정의(drift 방지), 전사 부담은 고정 체크리스트 기반 생성, reset 전 reference 아카이브.

### 2.3 codex web access
- codex 0.137.0 `codex exec` 사용. 내부 추론 기반 비평 수신(직접 웹 큐레이션은 Claude WebSearch가 담당).

## 3. codex 분석 (모델 교차 검증)
- 호출: `codex exec --skip-git-repo-check` (방향성 second opinion).
- 응답 핵심: 위 2.2 1~4. 전부 채택 가치 높음(특히 honest vertical slice + 인프라 페이즈 선행 + reference 아카이브).
- 보안 게이트: 전송 텍스트에 시크릿/PII/토큰 패턴 0건 (계획 설명만 전송).

## 4. Claude vs codex 교차 보고
| 항목 | Claude 잠정 | codex 의견 | 통합 결정 |
|------|------------|-----------|----------|
| GUI | 제외(headless) | 제외 적절, "engine"으로 명명 + session 추상화 | 채택: headless engine + 얇은 IdeSession/Document |
| 페이즈 수 | 4~5 (README 기준) | ~12-15 (인프라 선행) | 채택: fine-grained, 인프라 페이즈 추가 → 사용자 확인 |
| 동작 깊이 | "구조+주석" | 주석만이면 가짜동작 위험 → vertical slice 강제 | 채택: 각 페이즈 최소1 진짜 동작 + 나머지 주석 |
| reference 보관 | 미정 | reset 전 아카이브 필수 | 채택: reference 아카이브 → 사용자 확인 |
| 빌드 버전 | Gradle/JUnit 최신 | 명시 안함 | Gradle 9.1+(wrapper), JUnit 6.1.0 → 사용자 확인 |

## 5. 방향성 질문 (B2 게이트에서 AskUserQuestion으로 제시)
1. 범위: headless engine으로 한정(GUI 제외)? 
2. 페이즈 granularity: fine(~12-14) vs coarse(4-5)?
3. reset 후 reference 아카이브 보관?
4. 빌드 버전: Gradle 9.x + JUnit 6 최신 vs JUnit 5 관행?

## 6. 호출 기록
| 단계 | 도구 | 입력 해시(sha256 앞12) | 결과 | 시각 |
|------|------|----------------------|------|------|
| B1.5 | WebSearch×2 | n/a | Gradle9.1/JUnit6.1 확인 | 2026-06-06 |
| B1.6 | codex exec | (계획 설명, 시크릿 0건) | 방향 보강 4건 채택 | 2026-06-06 |
