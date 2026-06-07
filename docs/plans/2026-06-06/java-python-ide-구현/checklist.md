# checklist.md — java_ide / python_ide 구현

## 페이즈 게이트 추적

### Java (`./gradlew test`)
| # | 페이즈 | 테스트작성 | 구현 | 게이트 | 비고 |
|---|--------|:---:|:---:|:---:|------|
| 0 | 스켈레톤/하네스 | ☐ | ☐ | ☐ | Gradle9 wrapper + JUnit6 + smoke |
| 1 | 소스 모델 | ☐ | ☐ | ☐ | |
| 2 | 진단 모델 | ☐ | ☐ | ☐ | |
| 3 | 토큰 | ☐ | ☐ | ☐ | |
| 4 | 렉서 코어 | ☐ | ☐ | ☐ | |
| 5 | 렉서 언어고유(제네릭/주석) | ☐ | ☐ | ☐ | |
| 6 | AST 노드 | ☐ | ☐ | ☐ | |
| 7 | 파서 표현식 | ☐ | ☐ | ☐ | |
| 8 | 파서 문장/선언+에러복구 | ☐ | ☐ | ☐ | |
| 9 | 심볼테이블 | ☐ | ☐ | ☐ | |
| 10 | 의미분석 진단 | ☐ | ☐ | ☐ | |
| 11 | 하이라이트 | ☐ | ☐ | ☐ | |
| 12 | 자동완성+정의이동 | ☐ | ☐ | ☐ | |
| 13 | 통합 IdeSession | ☐ | ☐ | ☐ | |

### Python (`python -m pytest`)
| # | 페이즈 | 테스트작성 | 구현 | 게이트 | 비고 |
|---|--------|:---:|:---:|:---:|------|
| 0 | 스켈레톤/하네스 | ☐ | ☐ | ☐ | pytest + smoke |
| 1 | 소스 모델 | ☐ | ☐ | ☐ | |
| 2 | 진단 모델 | ☐ | ☐ | ☐ | |
| 3 | 토큰 | ☐ | ☐ | ☐ | |
| 4 | 렉서 코어 | ☐ | ☐ | ☐ | |
| 5 | 렉서 언어고유(INDENT/DEDENT) | ☐ | ☐ | ☐ | |
| 6 | AST 노드 | ☐ | ☐ | ☐ | |
| 7 | 파서 표현식 | ☐ | ☐ | ☐ | |
| 8 | 파서 문장/선언+에러복구 | ☐ | ☐ | ☐ | |
| 9 | 심볼테이블 | ☐ | ☐ | ☐ | |
| 10 | 의미분석 진단 | ☐ | ☐ | ☐ | |
| 11 | 하이라이트 | ☐ | ☐ | ☐ | |
| 12 | 자동완성+정의이동 | ☐ | ☐ | ☐ | |
| 13 | 통합 IdeSession | ☐ | ☐ | ☐ | |

## 진행 순서 (codex 반영: 인터리빙)
- [x] 체크포인트1: Java 0~5 → Python 0~5 (인프라+렉서, API drift 조기 차단) — Java 게이트 green, Python 24 passed
- [x] 체크포인트2: Java 6~10 → Python 6~10 (AST+파서+의미) — Java green, Python 48 passed
- [x] 체크포인트3: Java 11~13 → Python 11~13 (기능+통합) — Java 55 passed, Python 58 passed

## 후속 단계
- [x] [E] 최종 통합 검증: Java 58 + Python 61 = 119 tests green
- [x] [E] codex 테스트 검증(B5): false-green 차단 3종 보강 추가
- [x] [F] reference 아카이브 → docs/reference/{java_ide,python_ide} (빌드/테스트 green 확인)
- [x] [G] phase 문서 전사 → docs/phases/{java,python}/ (28개 + 목차, Red→Green→Gate)
- [x] [H] java_ide/python_ide skeleton 리셋(Java 42+Python 30 placeholder) + skeleton smoke green
- [x] learned.md 작성 + project-overview.md 작성 + 루트 README 안내

## 단계별 codex 호출 기록
| 단계 | 호출 ID/시각 | 입력 해시(sha256 앞12) | 응답 요약 / 스킵 사유 | 보안 스캔 |
|------|-------------|----------------------|----------------------|----------|
| B1.6 방향 교차검증 | 2026-06-06 | (계획 설명) | honest slice/인프라 페이즈/reference 아카이브 4건 채택 | 매칭 0건 |
| B3 plan 검토 | 2026-06-06 | (plan 설명) | 인터리빙·계약동결·subset명시·phase12좁힘·Red/Green문서·실행가능reference 등 10/11 채택 | 매칭 0건 |
| B5 테스트 검증 | (대기) | | | |
