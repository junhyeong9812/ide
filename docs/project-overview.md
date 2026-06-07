# 프로젝트 개요 (Project Overview)

## 프로젝트 정보
- 프로젝트명: 학습용 IDE 만들기 (java_ide / python_ide)
- 기술 스택: Java 25 + Gradle 9.1 + JUnit 6.1 / Python 3.12 + pytest
- 아키텍처 패턴: 헤드리스 IDE frontend engine. compiler 레이어(lexer/parser/analyzer) + IDE 레이어(features/session) 분리.
- 목적: IDE 동작 원리를 페이즈별 따라치기로 학습.

## 디렉토리 구조
```
ide/
├── README.md            # 따라치기 안내(전체 워크플로)
├── java_ide/            # 스켈레톤(빌드설정 + placeholder + phase-0 smoke). 직접 타이핑.
├── python_ide/          # 스켈레톤(pyproject + placeholder + phase-0 smoke).
└── docs/
    ├── phases/{java,python}/   # 페이즈 문서 0~13 (Red→Green→Gate) + README 목차
    ├── reference/{java_ide,python_ide}/   # 검증된 완성본(답안)
    ├── plans/2026-06-06/java-python-ide-구현/  # research/master-plan/context/checklist/learned
    ├── _gen_phase_docs.py     # 페이즈 문서 생성기(reference→phases)
    └── _reset_skeleton.py     # 스켈레톤 리셋기
```

## 핵심 모듈/컴포넌트 (양 언어 미러링)
| 모듈 | Java 경로 | Python 경로 | 역할 |
|------|-----------|-------------|------|
| source | ide/source | ide/source.py | Position/Range/SourceText |
| diagnostic | ide/diagnostic | ide/diagnostic.py | Severity/Diagnostic/Collector |
| lexer | ide/lexer | ide/lexer/ | TokenType/Token/Lexer |
| parser | ide/parser(+ast) | ide/parser/ | AST/Precedence/Parser |
| analyzer | ide/analyzer | ide/analyzer/ | Symbol/Scope/SemanticAnalyzer |
| features | ide/features | ide/features/ | Highlighter/Completion/GotoDefinition |
| session | ide/session | ide/session.py | IdeSession(오케스트레이션) |

## 의존성
| 라이브러리 | 버전 | 용도 |
|-----------|------|------|
| Gradle | 9.1.0 wrapper | Java 빌드 (Java 25 지원) |
| JUnit | 6.1.0 (junit-bom) | Java 테스트 |
| pytest | 9.x | Python 테스트 |

## 테스트 구조
- Java: `src/test/java/ide/...`, 실행 `cd java_ide && ./gradlew test` — **58 tests**.
- Python: `tests/`, 실행 `cd python_ide && python -m pytest` — **61 tests**.
- 스켈레톤 상태에서는 phase-0 smoke 1개만 green(나머지는 placeholder).

## 현재 상태
- 단계: 학습 자료 완성. java_ide/python_ide 는 따라치기용 스켈레톤, reference 에 검증된 완성본.
- 알려진 한계(의도적): 증분 파싱·디바운싱 없음, 타입검사/오버로딩/접근제어 최소, f-string 중첩·텍스트블록 미구현(주석으로 안내). 모두 확장 포인트로 표시.
