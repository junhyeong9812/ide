# Java IDE 구현 로드맵 (Java로 구현)

## 프로젝트 개요

Java 언어를 위한 학습용 IDE를 Java로 직접 구현한다.
렉서 → 파서 → AST → 시맨틱 분석 → 에디터 통합까지 전 과정을 경험하며,
Java라는 언어의 타입 시스템과 객체지향 구조를 깊이 이해하는 것이 목표다.

---

## Java 언어의 핵심 특성 (IDE 구현 관점)

Python과 대비되는 Java만의 특성:

- **정적 타입 시스템**: 모든 변수에 타입 선언이 필요하다. 타입 검사가 컴파일 타임에 이루어지므로 IDE에서 할 수 있는 검사가 훨씬 많다.
- **중괄호 기반 블록**: `{}`로 블록을 구분하므로 INDENT/DEDENT 같은 처리가 불필요. 대신 중괄호 매칭이 중요하다.
- **클래스 필수 구조**: 모든 코드가 클래스 안에 존재해야 한다. 최상위 레벨은 항상 `class` 또는 `interface`.
- **접근 제어자**: `public`, `private`, `protected`, `default` — IDE가 접근 가능 여부를 검사할 수 있다.
- **제네릭**: `List<String>`, `Map<K, V>` — 파서와 타입 검사기 모두에서 복잡도를 높인다.
- **오버로딩/오버라이딩**: 같은 이름의 메서드가 파라미터에 따라 다른 동작. 심볼 테이블이 복잡해진다.
- **패키지 시스템**: `import`가 파일 시스템 경로와 연결된다.
- **예외 체계**: checked exception은 컴파일 타임 검사 대상이다.

---

## Phase 1: 렉서 (Lexer / Tokenizer)

### 목표
Java 소스코드를 토큰 스트림으로 변환한다.

### 구현할 토큰 종류

| 카테고리 | 토큰 예시 |
|----------|-----------|
| 키워드 | `public`, `private`, `protected`, `class`, `interface`, `extends`, `implements`, `static`, `final`, `abstract`, `void`, `if`, `else`, `for`, `while`, `do`, `switch`, `case`, `break`, `continue`, `return`, `new`, `this`, `super`, `try`, `catch`, `finally`, `throw`, `throws`, `import`, `package`, `instanceof`, `enum`, `record` |
| 원시 타입 | `int`, `long`, `double`, `float`, `boolean`, `char`, `byte`, `short` |
| 식별자 | 변수명, 메서드명, 클래스명 |
| 리터럴 | 정수(`42`, `0xFF`, `0b1010`, `100_000`), 실수(`3.14`, `1.0e10`), 문자(`'a'`), 문자열(`"hello"`), 텍스트 블록(`"""..."""`), 불리언(`true`, `false`), `null` |
| 연산자 | `+`, `-`, `*`, `/`, `%`, `==`, `!=`, `<`, `>`, `<=`, `>=`, `&&`, `||`, `!`, `&`, `|`, `^`, `~`, `<<`, `>>`, `>>>`, `=`, `+=`, `-=`, `++`, `--`, `? :`, `->`, `::` |
| 구분자 | `(`, `)`, `[`, `]`, `{`, `}`, `;`, `,`, `.`, `@`, `...` |
| 특수 | `EOF` |
| 주석 | `// 한 줄`, `/* 여러 줄 */`, `/** Javadoc */` |

### Python 대비 차이점
- INDENT/DEDENT 불필요 (중괄호 기반)
- 세미콜론이 문장 종결자
- 제네릭의 `<`, `>` 와 비교 연산자 구분이 필요 (`List<String>` vs `a < b`)
- 어노테이션 `@Override`와 같은 `@` 접두사 처리
- 숫자 리터럴의 접미사: `10L`, `3.14f`, `0xFF`

### 핵심 난관: 제네릭과 비교 연산자 구분

```
어려운 케이스:
  List<String>          → < 는 제네릭 시작
  if (a < b)            → < 는 비교 연산자
  Map<String, List<Integer>>  → >> 는 제네릭 닫기 (shift 연산자 아님)

해결 전략:
  렉서 단계에서는 구분하지 않고, 파서에서 문맥으로 결정한다.
  < 와 > 는 항상 단일 토큰으로 발행하고,
  파서가 타입 문맥인지 표현식 문맥인지에 따라 해석한다.
```

### 파일 구조
```
java-ide/
├── src/main/java/ide/
│   ├── lexer/
│   │   ├── TokenType.java     // 토큰 타입 enum
│   │   ├── Token.java          // Token 클래스 (type, value, line, column)
│   │   └── Lexer.java          // Lexer 클래스
│   └── ...
├── src/test/java/ide/
│   └── lexer/
│       └── LexerTest.java
```

### 테스트 케이스
```java
// 입력
public class Hello {
    public static void main(String[] args) {
        System.out.println("Hello, World!");
    }
}

// 기대 출력 토큰 스트림
KEYWORD:public, KEYWORD:class, IDENTIFIER:Hello, LBRACE,
KEYWORD:public, KEYWORD:static, KEYWORD:void, IDENTIFIER:main,
LPAREN, IDENTIFIER:String, LBRACKET, RBRACKET, IDENTIFIER:args, RPAREN, LBRACE,
IDENTIFIER:System, DOT, IDENTIFIER:out, DOT, IDENTIFIER:println,
LPAREN, STRING:"Hello, World!", RPAREN, SEMICOLON,
RBRACE, RBRACE, EOF
```

---

## Phase 2: 파서 (Parser)

### 목표
토큰 스트림을 AST로 변환한다. 재귀 하강 파서를 사용한다.

### 구현 순서 (난이도순)

**2-1. 표현식 (Expression)**
- 리터럴: 숫자, 문자, 문자열, boolean, null
- 이항 연산: 산술, 비교, 논리, 비트 (Pratt 파싱으로 우선순위 처리)
- 단항 연산: `!`, `-`, `++`, `--` (전위/후위)
- 삼항 연산: `condition ? a : b`
- 메서드 호출: `obj.method(args)`
- 배열 접근: `arr[i]`
- 객체 생성: `new ClassName(args)`
- 캐스팅: `(int) value`
- instanceof: `obj instanceof Type`

**2-2. 문장 (Statement)**
- 변수 선언: `int x = 10;`, `final String name = "hello";`
- 할당: `x = 10;`, `x += 5;`
- 조건문: `if/else if/else`
- 반복문: `for`, `while`, `do-while`, enhanced for (`for (int x : list)`)
- switch 문 (전통 + 최신 switch expression)
- return, break, continue
- try/catch/finally, throw

**2-3. 선언 (Declaration)**
- 클래스 선언: `public class MyClass extends Base implements I1, I2 { ... }`
- 인터페이스 선언: `interface Drawable { void draw(); }`
- 메서드 선언: 접근 제어자, 반환 타입, 파라미터, 본문
- 필드 선언: 접근 제어자, 타입, 초기값
- 생성자: 클래스 이름과 동일한 메서드
- enum 선언
- 어노테이션 사용: `@Override`, `@SuppressWarnings("...")`

**2-4. 타입 표현**
- 원시 타입: `int`, `boolean`, ...
- 참조 타입: `String`, `MyClass`
- 배열 타입: `int[]`, `String[][]`
- 제네릭 타입: `List<String>`, `Map<String, List<Integer>>`
- 와일드카드: `? extends Number`, `? super Integer`

**2-5. 고급 구문 (나중에 추가)**
- 람다: `(a, b) -> a + b`
- 메서드 참조: `String::valueOf`
- record 클래스
- sealed 클래스
- 패턴 매칭 instanceof

### AST 노드 설계

```java
// 기본 노드
public abstract class ASTNode {
    int line;
    int column;
}

// 표현식 노드 예시
public class BinaryExpr extends Expression {
    Expression left;
    String operator;     // "+", "-", "&&", etc.
    Expression right;
}

public class MethodCallExpr extends Expression {
    Expression object;       // null이면 this 또는 static
    String methodName;
    List<Expression> arguments;
    List<TypeNode> typeArguments;  // 제네릭 메서드 호출
}

public class NewExpr extends Expression {
    TypeNode type;
    List<Expression> arguments;
}

// 문장 노드 예시
public class VariableDecl extends Statement {
    List<Modifier> modifiers;  // public, static, final 등
    TypeNode type;
    String name;
    Expression initializer;    // nullable
}

public class MethodDecl extends ClassMember {
    List<Modifier> modifiers;
    List<AnnotationNode> annotations;
    TypeNode returnType;
    String name;
    List<Parameter> parameters;
    List<TypeNode> throwsList;
    BlockStatement body;       // 인터페이스 추상 메서드면 null
}

public class ClassDecl extends ASTNode {
    List<Modifier> modifiers;
    List<AnnotationNode> annotations;
    String name;
    List<TypeParameter> typeParameters;  // 제네릭 <T, U>
    TypeNode superClass;                 // extends
    List<TypeNode> interfaces;           // implements
    List<ClassMember> members;
}

// 타입 노드
public class TypeNode extends ASTNode {
    String name;                         // "int", "String", "List"
    List<TypeNode> typeArguments;         // 제네릭 인자
    int arrayDimensions;                 // int[][] → 2
    boolean isWildcard;                  // ? extends ...
    TypeNode bound;                      // extends/super 바운드
}
```

### 파일 구조
```
java-ide/
├── src/main/java/ide/
│   ├── parser/
│   │   ├── ast/
│   │   │   ├── ASTNode.java
│   │   │   ├── Expression.java    // 모든 Expression 서브클래스
│   │   │   ├── Statement.java     // 모든 Statement 서브클래스
│   │   │   ├── Declaration.java   // ClassDecl, MethodDecl 등
│   │   │   └── TypeNode.java      // 타입 표현
│   │   ├── Parser.java            // 재귀 하강 파서
│   │   └── Precedence.java        // 연산자 우선순위
```

### 에러 복구 전략 (IDE용 핵심)
- **동기화 토큰**: 에러 시 다음 `;`, `}`, 또는 클래스/메서드 선언 시작까지 건너뛰기
- **불완전 노드**: `if (x ==` 상태에서도 IfStatement 생성, 조건부를 Incomplete로 마킹
- **괄호 매칭**: `{`에 대응하는 `}` 누락 시 자동 삽입 후 경고
- **세미콜론 삽입**: `)` 뒤에 `;` 누락 시 자동 삽입 (경고와 함께)

---

## Phase 3: 시맨틱 분석 (Semantic Analysis)

### 목표
AST를 순회하면서 타입 검사, 스코프 관리, 접근 제어 검증을 수행한다.

### 3-1. 심볼 테이블 (Symbol Table)

```java
public class Symbol {
    String name;
    SymbolKind kind;       // VARIABLE, METHOD, CLASS, FIELD, PARAMETER, PACKAGE
    TypeInfo type;          // 정적 타입 정보
    List<Modifier> modifiers;
    Location definedAt;     // (file, line, column)
    Scope scope;
}

public class MethodSymbol extends Symbol {
    List<TypeInfo> parameterTypes;
    TypeInfo returnType;
    List<TypeInfo> throwsTypes;
    List<TypeParameter> typeParams;
}

public class ClassSymbol extends Symbol {
    ClassSymbol superClass;
    List<ClassSymbol> interfaces;
    Map<String, Symbol> members;
}

public class Scope {
    Scope parent;
    Map<String, Symbol> symbols;
    List<Scope> children;
    ScopeType type;        // CLASS, METHOD, BLOCK, STATIC_INIT
}
```

### 3-2. 타입 검사 (Python과 가장 큰 차이점)

Java는 정적 타입이므로 IDE에서 할 수 있는 검사가 매우 풍부하다:

| 검사 | 설명 | 에러 예시 |
|------|------|-----------|
| 타입 불일치 | 할당, 전달, 반환 시 타입 호환성 | `String x = 10;` |
| 메서드 시그니처 | 파라미터 개수, 타입 매칭 | `add(1, "two")` — int 기대 |
| 반환 타입 | 메서드 선언과 실제 반환값 | `int f() { return "hi"; }` |
| 접근 제어 | private/protected 접근 위반 | 외부 클래스에서 private 필드 접근 |
| final 재할당 | final 변수에 재할당 시도 | `final int x = 1; x = 2;` |
| static 접근 | 인스턴스 컨텍스트에서 static, 또는 그 반대 | `this.staticMethod()` 경고 |
| 오버라이드 검증 | @Override 메서드가 실제로 부모에 존재하는지 | `@Override void foo()` — 부모에 없음 |
| 미초기화 변수 | 초기화 없이 지역 변수 사용 | `int x; System.out.println(x);` |
| 누락된 return | 모든 경로에서 반환하는지 | if에서만 return하고 else 없음 |
| 추상 메서드 구현 | 추상 클래스/인터페이스 메서드를 모두 구현했는지 | |
| checked exception | 처리되지 않은 checked exception | `new FileReader("f")` — IOException 미처리 |

### 3-3. 오버로딩 해석 (Method Resolution)

```
int add(int a, int b) { ... }
double add(double a, double b) { ... }
String add(String a, String b) { ... }

add(1, 2)         → int 버전 선택
add(1.0, 2.0)     → double 버전 선택
add("a", "b")     → String 버전 선택
add(1, 2.0)       → double 버전 (자동 확대 변환)

해석 알고리즘:
1. 후보 메서드 수집 (같은 이름)
2. 인자 타입과 파라미터 타입 매칭
3. 정확한 매칭 우선, 없으면 확대 변환(widening) 고려
4. 여전히 모호하면 → 컴파일 에러
```

### 3-4. 타입 추론 (var, 제네릭)

```java
var list = new ArrayList<String>();   // list의 타입 → ArrayList<String>
var x = 10;                           // x의 타입 → int
```

### 파일 구조
```
java-ide/
├── src/main/java/ide/
│   ├── analyzer/
│   │   ├── SymbolTable.java
│   │   ├── Symbol.java
│   │   ├── Scope.java
│   │   ├── TypeChecker.java       // 타입 호환성 검사
│   │   ├── MethodResolver.java    // 오버로딩 해석
│   │   ├── AccessChecker.java     // 접근 제어 검증
│   │   ├── FlowAnalyzer.java      // 초기화, 도달 가능성 분석
│   │   └── Diagnostics.java       // 에러/경고 관리
```

---

## Phase 4: IDE 기능 구현

### 4-1. 구문 하이라이팅 (Syntax Highlighting)

```java
Map<TokenType, String> TOKEN_COLORS = Map.of(
    TokenType.KEYWORD,     "#CC7832",  // 주황 (IntelliJ 스타일)
    TokenType.STRING,      "#6A8759",  // 초록
    TokenType.NUMBER,      "#6897BB",  // 파랑
    TokenType.COMMENT,     "#808080",  // 회색
    TokenType.ANNOTATION,  "#BBB529",  // 노랑
    TokenType.CLASS_NAME,  "#A9B7C6",  // 밝은 회색
    TokenType.METHOD_NAME, "#FFC66D",  // 밝은 주황
    TokenType.OPERATOR,    "#CC7832",  // 주황
    TokenType.TYPE,        "#CC7832"   // 원시 타입도 키워드 색
);
```

### 4-2. 실시간 에러 진단

Python IDE와 동일한 파이프라인이지만, Java의 정적 타입 덕분에 더 많은 에러를 잡을 수 있다:

```
사용자 입력 → 렉서 → 파서 → 시맨틱 분석(타입 검사 포함)
    ↓                                              ↓
에디터 표시 ← ─────── 에러/경고 목록 ← ─────────────┘
```

### 4-3. 자동 완성 (Autocomplete)

Java는 정적 타입이므로 자동완성이 훨씬 정확하다:

```
트리거와 동작:
- `.` 입력 시:
  → 변수의 선언된 타입에서 public 메서드/필드 목록
  → 예: String 타입 → length(), charAt(), substring(), ...
  
- 클래스 이름 타이핑 중:
  → import된 클래스 + java.lang 패키지 클래스 목록
  
- `new ` 뒤:
  → 알려진 클래스 중 생성자가 있는 것들
  
- `@` 뒤:
  → 알려진 어노테이션 목록
  
- 메서드 파라미터 위치:
  → 해당 위치의 기대 타입에 맞는 변수/표현식 추천
```

### 4-4. 정의로 이동 (Go to Definition)

심볼 테이블에서 해당 심볼의 정의 위치를 반환. Java는 여러 파일에 걸칠 수 있으므로 파일 경로도 포함.

### 4-5. 리팩토링 기초

- **이름 변경**: 심볼 테이블에서 해당 심볼의 모든 참조를 찾아 일괄 변경
- **미사용 import 제거**: 시맨틱 분석에서 사용되지 않는 import 감지 후 제거
- **메서드 추출**: 선택 영역의 변수 의존성 분석 후 새 메서드로 추출

### 4-6. UI 구현 옵션

**옵션 A: Swing GUI**
```
장점: Java 표준 라이브러리, JTextPane으로 하이라이팅 구현 가능
단점: UI가 다소 구식
추천: 학습 목적에 가장 적합. JTextPane + StyledDocument 조합
```

**옵션 B: JavaFX**
```
장점: 더 현대적인 UI, CSS 스타일링
단점: 별도 의존성 필요
추천: 좀 더 완성도 높은 UI를 원할 때
```

**옵션 C: 웹 기반 (Spring Boot + 프론트엔드)**
```
장점: 풍부한 UI
단점: 프론트엔드 작업 필요
구조: Java 백엔드에서 분석 → REST API → 프론트엔드 렌더링
```

---

## Phase 5: 성능 최적화

### 증분 파싱
- 중괄호 매칭을 이용한 영향 범위 계산
- 변경된 메서드 본문만 재파싱 (클래스 구조는 유지)
- 토큰 캐시: 변경되지 않은 줄의 토큰 재사용

### 멀티스레드 분석
- Java는 멀티스레드에 강하므로:
  - UI 스레드: 사용자 입력, 하이라이팅 (렉서 기반, 빠름)
  - 백그라운드 스레드: 풀 파싱 + 시맨틱 분석 (느리지만 정확)
  - 결과를 SwingUtilities.invokeLater()로 UI에 반영

### 지연 분석 (Lazy Analysis)
- 현재 편집 중인 파일만 풀 분석
- 다른 파일은 클래스/메서드 시그니처만 파싱 (본문 건너뛰기)
- 필요할 때(Go to Definition 등) 온디맨드로 풀 파싱

---

## 전체 프로젝트 구조

```
java-ide/
├── src/main/java/ide/
│   ├── lexer/
│   │   ├── TokenType.java
│   │   ├── Token.java
│   │   └── Lexer.java
│   ├── parser/
│   │   ├── ast/
│   │   │   ├── ASTNode.java
│   │   │   ├── Expression.java
│   │   │   ├── Statement.java
│   │   │   ├── Declaration.java
│   │   │   └── TypeNode.java
│   │   ├── Parser.java
│   │   └── Precedence.java
│   ├── analyzer/
│   │   ├── SymbolTable.java
│   │   ├── Symbol.java
│   │   ├── Scope.java
│   │   ├── TypeChecker.java
│   │   ├── MethodResolver.java
│   │   ├── AccessChecker.java
│   │   ├── FlowAnalyzer.java
│   │   └── Diagnostics.java
│   ├── editor/
│   │   ├── Highlighter.java
│   │   ├── Autocomplete.java
│   │   ├── GotoDefinition.java
│   │   ├── Refactoring.java
│   │   └── EditorUI.java         // Swing 기반 UI
│   └── Main.java
├── src/test/java/ide/
│   ├── lexer/LexerTest.java
│   ├── parser/ParserTest.java
│   ├── analyzer/TypeCheckerTest.java
│   └── fixtures/                  // 테스트용 .java 파일들
├── build.gradle (또는 pom.xml)
└── README.md
```

---

## 마일스톤 체크리스트

- [ ] **M1**: 렉서 완성 — 모든 Java 토큰 인식, 제네릭 `<>` 토큰 분리
- [ ] **M2**: 파서 기본 — 클래스 선언, 메서드, 변수, if/for/while 파싱
- [ ] **M3**: AST 시각화 — 파싱 결과를 트리 형태로 출력
- [ ] **M4**: 타입 시스템 기초 — 원시 타입 + String에 대한 타입 검사
- [ ] **M5**: 심볼 테이블 — 클래스/메서드/필드/변수 심볼 관리
- [ ] **M6**: 구문 하이라이팅 — Swing JTextPane에서 토큰 기반 색상
- [ ] **M7**: 실시간 에러 — 렉서/파서/타입 에러 통합 표시
- [ ] **M8**: 자동완성 — 타입 기반 메서드/필드 추천 (`.` 입력 시)
- [ ] **M9**: 정의 이동 — 심볼 클릭으로 정의 위치 점프
- [ ] **M10**: 파서 확장 — 제네릭, 람다, enum, 어노테이션
- [ ] **M11**: 오버로딩 해석 — 메서드 호출 시 올바른 시그니처 선택
- [ ] **M12**: 접근 제어 — private/protected/public 위반 감지

---

## Python IDE 대비 Java IDE의 주요 차이점 요약

| 관점 | Python IDE | Java IDE |
|------|-----------|----------|
| 렉서 난이도 | INDENT/DEDENT 처리가 핵심 | 제네릭 `<>` vs 비교 연산자 구분이 핵심 |
| 파서 복잡도 | 상대적으로 단순한 문법 | 접근 제어자, 제네릭, 어노테이션으로 복잡 |
| 타입 검사 | 선택적 (type hint 기반) | 필수이자 핵심 — IDE의 가장 큰 가치 |
| 자동완성 정확도 | 동적 타입이라 제한적 | 정적 타입 덕분에 매우 정확 |
| 오버로딩 | 없음 | 해석 알고리즘 필요 |
| 스코프 규칙 | LEGB (비교적 단순) | 클래스 계층, 패키지, 접근 제어자로 복잡 |
| 파일 구조 | 단일 파일도 가능 | 패키지 = 디렉토리, 클래스 = 파일 (관례) |

---

## 참고 자료

- Java 언어 명세 (JLS): https://docs.oracle.com/javase/specs/jls/se21/html/index.html
- OpenJDK 컴파일러 소스 (javac): `langtools/src/share/classes/com/sun/tools/javac/`
- Crafting Interpreters (Bob Nystrom): 렉서/파서 구현의 최고 참고서
- Eclipse JDT: Java IDE의 오픈소스 레퍼런스 구현
- IntelliJ Platform SDK 문서: IDE 아키텍처 참고
