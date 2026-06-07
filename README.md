# 학습용 IDE 만들기 (java_ide / python_ide)

IDE의 동작 원리(소스 → 토큰 → AST → 의미분석 → IDE 기능)를 **직접 따라치며** 이해하는 프로젝트.
GUI 없는 헤드리스 "IDE frontend engine"이며, Java와 Python으로 **1:1 미러링** 구현한다.

## 디렉토리 구조

```
ide/
├── java_ide/        ← 따라치기용 스켈레톤 (빈 placeholder + 빌드설정). 여기에 직접 타이핑.
├── python_ide/      ← 따라치기용 스켈레톤 (빈 placeholder + pyproject).
└── docs/
    ├── phases/
    │   ├── java/    ← Java 페이즈 문서 0~13 (Red→Green→Gate). README.md 가 목차.
    │   └── python/  ← Python 페이즈 문서 0~13.
    ├── reference/
    │   ├── java_ide/    ← 완성본(검증됨, Java 58 tests green). 막히면 대조.
    │   └── python_ide/  ← 완성본(검증됨, Python 61 tests green).
    └── plans/2026-06-06/java-python-ide-구현/   ← 설계/리서치/계획 기록
```

## 따라치는 방법

1. `docs/phases/java/README.md` (또는 `python`) 목차를 연다.
2. **Phase 00 부터 순서대로** 각 문서를 보며:
   - **1. Red**: 테스트 파일을 스켈레톤에 그대로 타이핑한다(아직 구현이 없어 실패/컴파일 에러).
   - **2. Green**: 구현 파일을 타이핑한다.
   - **3. Gate**: 게이트 명령으로 통과를 확인하고 다음 페이즈로.
3. 막히면 `docs/reference/{lang}_ide` 의 같은 경로 완성본과 대조한다.

### 게이트 명령
- Java: `cd java_ide && ./gradlew test`  (Java 25 toolchain + Gradle 9.1 + JUnit 6.1)
- Python: `cd python_ide && python -m pytest`  (Python 3.12 + pytest)

> Java Phase 0 에서 Gradle wrapper 를 한 번 생성한다: `gradle wrapper --gradle-version 9.1.0 --distribution-type bin`

## 14개 공유 페이즈 (양 언어 동일 책임)

| # | 페이즈 | 핵심(honest slice) |
|---|--------|--------------------|
| 0 | 스켈레톤/하네스 | smoke test green |
| 1 | 소스 모델 | offset ↔ (line,col) 변환 |
| 2 | 진단 모델 | 위치순 정렬 진단 |
| 3 | 토큰 | TokenType/Token |
| 4 | 렉서 코어 | `x = 10 + y` 토크나이즈 |
| 5 | 렉서 언어고유 | Java 제네릭`<>`·주석 / Python INDENT·DEDENT |
| 6 | AST + 순회 | 노드 트리 + S-식 printer |
| 7 | 파서 표현식 | Pratt 우선순위 `(+ 1 (* 2 3))` |
| 8 | 파서 문장/선언 + 에러복구 | def/class + 동기화 복구 |
| 9 | 심볼테이블/스코프 | 중첩 lookup + 섀도잉 |
| 10 | 의미분석 | 미정의 이름 진단 |
| 11 | 하이라이트 | token → style 스팬 |
| 12 | 자동완성 + 정의이동 | 지역변수 한정 |
| 13 | 통합 IdeSession | 전체 파이프라인 end-to-end |

원래 로드맵(GUI/성능 등 포함)은 `java_ide/README.md`, `python_ide/README.md` 참고.
