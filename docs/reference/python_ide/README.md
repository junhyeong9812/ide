# Python IDE 구현 로드맵 (Python으로 구현)

## 프로젝트 개요

Python 언어를 위한 학습용 IDE를 Python으로 직접 구현한다.
렉서 → 파서 → AST → 시맨틱 분석 → 에디터 통합까지 전 과정을 경험하며,
Python이라는 언어의 내부 구조를 깊이 이해하는 것이 목표다.

---

## Python 언어의 핵심 특성 (IDE 구현 관점)

구현 전에 반드시 이해해야 할 Python만의 특이점들:

- **들여쓰기 기반 블록 구조**: 중괄호 `{}` 대신 들여쓰기가 문법의 일부다. 렉서 단계에서 INDENT/DEDENT 토큰을 생성해야 한다.
- **동적 타입**: 변수 선언 시 타입이 없다. 타입 검사를 하려면 타입 추론 또는 type hint 분석이 필요하다.
- **일급 함수/클래스**: 함수와 클래스 자체가 객체이므로, 심볼 테이블이 복잡해진다.
- **데코레이터, 컴프리헨션, 제너레이터**: 파서가 처리해야 할 특수 구문이 많다.
- **다중 할당, 언패킹**: `a, b = 1, 2` 같은 구문의 AST 표현이 필요하다.

---

## Phase 1: 렉서 (Lexer / Tokenizer)

### 목표
Python 소스코드를 토큰 스트림으로 변환한다.

### 구현할 토큰 종류

| 카테고리 | 토큰 예시 |
|----------|-----------|
| 키워드 | `def`, `class`, `if`, `else`, `elif`, `for`, `while`, `return`, `import`, `from`, `try`, `except`, `with`, `as`, `yield`, `lambda`, `pass`, `break`, `continue`, `and`, `or`, `not`, `in`, `is`, `True`, `False`, `None` |
| 식별자 | 변수명, 함수명, 클래스명 |
| 리터럴 | 정수(`42`), 실수(`3.14`), 문자열(`"hello"`, `'world'`, `f"..."`), 바이트(`b"..."`), 불리언 |
| 연산자 | `+`, `-`, `*`, `/`, `//`, `**`, `%`, `==`, `!=`, `<`, `>`, `<=`, `>=`, `=`, `+=`, `-=`, `->` |
| 구분자 | `(`, `)`, `[`, `]`, `{`, `}`, `:`, `,`, `.`, `;`, `@` |
| 특수 | `NEWLINE`, `INDENT`, `DEDENT`, `EOF` |
| 주석 | `# 한 줄 주석` |

### 핵심 난관: INDENT/DEDENT 처리

```
들여쓰기 스택 관리 알고리즘:
1. indent_stack = [0] 으로 시작
2. 새 줄의 공백 수 계산
3. 현재 스택 top보다 크면 → INDENT 토큰 발행, 스택에 push
4. 현재 스택 top보다 작으면 → 스택에서 일치할 때까지 pop, 각각 DEDENT 발행
5. 일치하는 값이 없으면 → IndentationError
```

### 주의사항
- 탭과 스페이스 혼용 감지
- 괄호 안에서는 NEWLINE 무시 (implicit line joining)
- 문자열 내부의 키워드를 토큰으로 잘못 인식하지 않을 것
- f-string 내부의 `{expression}` 처리 (중첩 렉싱)
- 여러 줄 문자열 (`"""..."""`) 처리

### 파일 구조
```
python_ide/
├── lexer/
│   ├── __init__.py
│   ├── token_types.py    # 토큰 타입 enum 정의
│   ├── token.py           # Token 클래스 (type, value, line, column)
│   └── lexer.py           # Lexer 클래스
├── tests/
│   └── test_lexer.py
```

### 테스트 케이스
```python
# 입력
def greet(name):
    if name:
        print(f"Hello, {name}!")
    return None

# 기대 출력 토큰 스트림
KEYWORD:def, IDENTIFIER:greet, LPAREN, IDENTIFIER:name, RPAREN, COLON, NEWLINE,
INDENT, KEYWORD:if, IDENTIFIER:name, COLON, NEWLINE,
INDENT, IDENTIFIER:print, LPAREN, FSTRING:"Hello, {name}!", RPAREN, NEWLINE,
DEDENT, KEYWORD:return, KEYWORD:None, NEWLINE,
DEDENT, EOF
```

---

## Phase 2: 파서 (Parser)

### 목표
토큰 스트림을 AST(추상 구문 트리)로 변환한다. 재귀 하강 파서(Recursive Descent Parser)를 사용한다.

### 구현 순서 (난이도순)

**2-1. 표현식 (Expression)**
- 리터럴: 숫자, 문자열, 불리언, None
- 이항 연산: `+`, `-`, `*`, `/` (연산자 우선순위 Pratt 파싱)
- 비교 연산: `==`, `!=`, `<`, `>` (Python은 체이닝 가능: `1 < x < 10`)
- 논리 연산: `and`, `or`, `not`
- 함수 호출: `func(arg1, arg2, key=val)`
- 인덱싱/슬라이싱: `a[0]`, `a[1:3]`
- 속성 접근: `obj.attr`

**2-2. 문장 (Statement)**
- 할당: `x = 10`, `a, b = 1, 2`
- 증강 할당: `x += 1`
- 조건문: `if/elif/else`
- 반복문: `for ... in ...`, `while`
- 함수 정의: `def func(params): body`
- 클래스 정의: `class MyClass(Base): body`
- return, break, continue, pass
- import / from ... import

**2-3. 고급 구문 (나중에 추가)**
- 리스트/딕셔너리/셋 컴프리헨션
- 람다 표현식
- 데코레이터
- try/except/finally
- with 문
- yield / async / await

### AST 노드 설계

```python
# 기본 노드
class ASTNode:
    line: int
    column: int

# 표현식 노드 예시
class BinaryOp(ASTNode):
    left: Expression
    operator: str        # "+", "-", "*", "/"
    right: Expression

class FunctionCall(ASTNode):
    callee: Expression
    arguments: list[Expression]
    keyword_args: dict[str, Expression]

# 문장 노드 예시
class FunctionDef(ASTNode):
    name: str
    params: list[Parameter]
    body: list[Statement]
    decorators: list[Expression]
    return_annotation: Optional[Expression]

class IfStatement(ASTNode):
    condition: Expression
    body: list[Statement]
    elif_clauses: list[tuple[Expression, list[Statement]]]
    else_body: Optional[list[Statement]]

class ClassDef(ASTNode):
    name: str
    bases: list[Expression]
    body: list[Statement]
    decorators: list[Expression]
```

### 파일 구조
```
python_ide/
├── parser/
│   ├── __init__.py
│   ├── ast_nodes.py      # 모든 AST 노드 클래스
│   ├── parser.py          # Parser 클래스 (재귀 하강)
│   └── precedence.py      # 연산자 우선순위 테이블
```

### 에러 복구 전략 (IDE용 핵심)
- **패닉 모드 복구**: 에러 발생 시 다음 문장 시작점(NEWLINE + 동일 들여쓰기)까지 토큰 건너뛰기
- **불완전 노드 허용**: `if x ==` 까지만 입력된 경우에도 IfStatement 노드를 생성하되, condition을 IncompleteExpression으로 마킹
- **삽입 복구**: 닫는 괄호 `)` 누락 시 자동 삽입 후 경고

---

## Phase 3: 시맨틱 분석 (Semantic Analysis)

### 목표
AST를 순회하면서 의미적 검증과 부가 정보를 수집한다.

### 3-1. 심볼 테이블 (Symbol Table)

```python
class Symbol:
    name: str
    kind: str              # "variable", "function", "class", "parameter", "module"
    defined_at: (int, int) # (line, column)
    type_hint: Optional[str]
    scope: Scope

class Scope:
    parent: Optional[Scope]
    symbols: dict[str, Symbol]
    children: list[Scope]
    scope_type: str        # "module", "function", "class", "comprehension"
```

스코프 규칙 (LEGB):
- **L**ocal: 함수 내부
- **E**nclosing: 외부 함수 (클로저)
- **G**lobal: 모듈 레벨
- **B**uilt-in: `print`, `len`, `range` 등

### 3-2. 검사 항목

| 검사 | 설명 | 에러 예시 |
|------|------|-----------|
| 미정의 변수 | 심볼 테이블에 없는 이름 참조 | `print(x)` — x가 정의 안 됨 |
| 미사용 변수 | 정의되었지만 참조 안 된 변수 | `x = 10` 후 사용 없음 (경고) |
| 미사용 import | import 했지만 쓰지 않음 | `import os` 후 사용 없음 |
| 재정의 경고 | 같은 스코프에서 변수 덮어쓰기 | `def f(): ...` 후 `f = 10` |
| 도달 불가 코드 | return 뒤의 코드 | `return x; print("hi")` |
| 잘못된 break/continue | 루프 바깥에서 사용 | `break` in non-loop context |
| 잘못된 return | 함수 바깥에서 사용 | 모듈 레벨 `return` |

### 3-3. 타입 힌트 분석 (선택적)

```python
def add(a: int, b: int) -> int:
    return a + b

add("hello", "world")  # 경고: str != int
```

### 파일 구조
```
python_ide/
├── analyzer/
│   ├── __init__.py
│   ├── symbol_table.py    # Symbol, Scope 클래스
│   ├── scope_analyzer.py  # AST 순회하며 스코프/심볼 구축
│   ├── type_checker.py    # 타입 힌트 기반 검사 (선택)
│   └── diagnostics.py     # 에러/경고 메시지 관리
```

---

## Phase 4: IDE 기능 구현

### 4-1. 구문 하이라이팅 (Syntax Highlighting)

렉서의 토큰 타입을 색상에 매핑한다.

```python
TOKEN_COLORS = {
    "KEYWORD":    "#FF6B6B",  # 빨강 계열
    "STRING":     "#98C379",  # 초록 계열
    "NUMBER":     "#D19A66",  # 주황 계열
    "COMMENT":    "#5C6370",  # 회색
    "FUNCTION":   "#61AFEF",  # 파랑 계열
    "CLASS":      "#E5C07B",  # 노랑 계열
    "OPERATOR":   "#C678DD",  # 보라 계열
    "IDENTIFIER": "#ABB2BF",  # 기본 텍스트
}
```

### 4-2. 실시간 에러 진단 (Diagnostics)

```
사용자 입력 → 렉서 → 파서(에러 복구 포함) → 시맨틱 분석
    ↓                                              ↓
에디터 표시 ← ─────── 에러/경고 목록 ← ─────────────┘
```

에러 종류:
- 렉서 에러: 잘못된 문자, 닫히지 않은 문자열
- 파서 에러: 문법 위반, 불완전한 구문
- 시맨틱 에러: 미정의 변수, 타입 불일치

### 4-3. 자동 완성 (Autocomplete)

현재 커서 위치의 스코프에서 사용 가능한 심볼 목록을 제공한다.

```
트리거 조건:
- `.` 입력 시 → 해당 객체의 속성/메서드 목록
- 식별자 타이핑 중 → 현재 스코프 + 상위 스코프의 심볼 필터링
- `import ` 뒤 → 알려진 모듈 목록
```

### 4-4. 정의로 이동 (Go to Definition)

심볼 테이블에서 해당 이름의 정의 위치 `(line, column)`을 반환한다.

### 4-5. UI 구현 옵션

**옵션 A: 터미널 기반 (curses/prompt_toolkit)**
```
장점: 외부 의존성 최소, Python만으로 완결
단점: UI가 제한적
추천 라이브러리: prompt_toolkit (자동완성 팝업 등 지원)
```

**옵션 B: 웹 기반 (Flask/FastAPI + 프론트엔드)**
```
장점: 풍부한 UI, 브라우저에서 동작
단점: 프론트엔드 작업 필요
구조: 백엔드에서 분석 → JSON API → 프론트엔드에서 렌더링
```

**옵션 C: tkinter GUI**
```
장점: Python 표준 라이브러리, 별도 설치 불필요
단점: UI가 투박
```

---

## Phase 5: 성능 최적화

### 증분 파싱 (Incremental Parsing)
- 파일 전체를 매번 파싱하지 않고, 변경된 줄만 다시 파싱
- 줄 단위 토큰 캐시 유지
- 변경된 줄의 INDENT/DEDENT가 이후 줄에 영향을 주면 해당 범위만 재파싱

### 디바운싱 (Debouncing)
- 키 입력마다 분석하지 않고, 입력이 멈춘 후 100~300ms 뒤에 분석 실행
- 타이핑 중에는 렉서 기반 하이라이팅만 적용 (빠름)
- 타이핑 멈추면 풀 파싱 + 시맨틱 분석 (느리지만 정확)

---

## 전체 프로젝트 구조

```
python_ide/
├── lexer/
│   ├── token_types.py
│   ├── token.py
│   └── lexer.py
├── parser/
│   ├── ast_nodes.py
│   ├── parser.py
│   └── precedence.py
├── analyzer/
│   ├── symbol_table.py
│   ├── scope_analyzer.py
│   ├── type_checker.py
│   └── diagnostics.py
├── editor/
│   ├── highlighter.py     # 토큰 → 색상 매핑
│   ├── autocomplete.py    # 자동완성 엔진
│   ├── goto_definition.py # 정의 이동
│   └── ui.py              # 에디터 UI
├── tests/
│   ├── test_lexer.py
│   ├── test_parser.py
│   ├── test_analyzer.py
│   └── test_fixtures/     # 테스트용 .py 파일들
├── main.py
└── README.md
```

---

## 마일스톤 체크리스트

- [ ] **M1**: 렉서 완성 — 모든 Python 토큰 인식, INDENT/DEDENT 정상 동작
- [ ] **M2**: 파서 기본 — 변수 할당, 산술 연산, if/for/while, 함수 정의 파싱
- [ ] **M3**: AST 시각화 — 파싱 결과를 트리 형태로 출력 (디버깅용)
- [ ] **M4**: 시맨틱 분석 기본 — 심볼 테이블 구축, 미정의 변수 감지
- [ ] **M5**: 구문 하이라이팅 — 토큰 기반 색상 적용
- [ ] **M6**: 실시간 에러 표시 — 렉서/파서/시맨틱 에러 통합 표시
- [ ] **M7**: 자동완성 — 스코프 기반 심볼 추천
- [ ] **M8**: 정의 이동 — 클릭/단축키로 정의 위치 점프
- [ ] **M9**: 파서 확장 — 클래스, 데코레이터, 컴프리헨션, try/except
- [ ] **M10**: 성능 최적화 — 증분 파싱, 디바운싱

---

## 참고 자료

- Python 공식 문법 명세: https://docs.python.org/3/reference/grammar.html
- CPython 렉서 소스: `Lib/tokenize.py` (Python으로 작성된 레퍼런스 구현)
- CPython AST 모듈: `ast` 모듈로 본인 파서의 결과를 검증 가능
- Crafting Interpreters (Bob Nystrom): 렉서/파서 구현의 최고 참고서
- Python `ast` 모듈 공식 문서: AST 노드 구조 레퍼런스
