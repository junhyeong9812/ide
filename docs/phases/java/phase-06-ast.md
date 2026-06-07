# java Phase 06 — AST 노드 + 순회

> **honest slice**: 노드 트리를 만들고 children() 순회와 S-식 printer 가 동작한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/parser/ast/AstTest.java`**

```java
package ide.parser.ast;

import ide.parser.ast.Expression.Binary;
import ide.parser.ast.Expression.Literal;
import ide.parser.ast.Expression.LiteralKind;
import ide.source.Position;
import ide.source.Range;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Phase 6 — AST 노드 + 순회의 honest slice 검증.
 * honest slice: 노드 트리를 만들고, children() 순회와 AstPrinter(visitor)가 실제로 동작한다.
 */
class AstTest {

    private static final Range R = new Range(new Position(1, 1, 0), new Position(1, 2, 1));

    private Literal num(String v) {
        return new Literal(R, LiteralKind.NUMBER, v);
    }

    @Test
    void childrenExposeSubtree() {
        Binary b = new Binary(R, num("1"), "+", num("2"));
        assertEquals(List.of(b.left(), b.right()), b.children());
    }

    @Test
    void preOrderWalkVisitsAllNodes() {
        Binary b = new Binary(R, num("1"), "+", num("2"));
        // binary + 두 리터럴 = 3개
        assertEquals(3, AstWalker.preOrder(b).size());
    }

    @Test
    void astPrinterProducesSExpr() {
        Binary b = new Binary(R, num("1"), "+", num("2"));
        assertEquals("(+ 1 2)", AstPrinter.toSExpr(b));
    }

    @Test
    void nodeCarriesRange() {
        assertEquals(R, num("7").range());
    }
}
```

## 2. Green — 구현 추가

**`src/main/java/ide/parser/ast/AstNode.java`**

```java
package ide.parser.ast;

import ide.source.Range;

import java.util.List;

/**
 * 모든 AST 노드의 최상위 타입.
 *
 * <p>sealed 로 닫아, 노드 종류가 {@link Expression}/{@link Statement}/{@link TypeNode} 셋뿐임을
 * 컴파일러가 알게 한다 → switch 패턴 매칭에서 누락을 잡아준다(IDE/분석기에 유용).
 *
 * <p>모든 노드는 {@link #range()}(소스 어디인지)와 {@link #children()}(하위 노드)를 제공한다.
 * children() 하나면 범용 순회(AstWalker)가 가능하다.
 */
public sealed interface AstNode permits Expression, Statement, TypeNode {

    Range range();

    /** 직속 하위 노드. 리프 노드는 빈 리스트. */
    List<AstNode> children();
}
```

**`src/main/java/ide/parser/ast/Expression.java`**

```java
package ide.parser.ast;

import ide.source.Range;

import java.util.List;

/**
 * 표현식 노드. 값을 만들어내는 구문.
 *
 * <p>toy subset 의 표현식 종류를 nested record 로 모아둔다(모두 public static).
 * sealed 로 종류를 고정하므로 파서/분석기의 switch 가 모든 경우를 강제로 다루게 된다.
 */
public sealed interface Expression extends AstNode
        permits Expression.Literal, Expression.Identifier, Expression.Binary,
                Expression.Unary, Expression.Call, Expression.Member, Expression.Error {

    enum LiteralKind { NUMBER, STRING, BOOL, NULL }

    /** 리터럴: 42, "hi", true, null. */
    record Literal(Range range, LiteralKind kind, String value) implements Expression {
        @Override public List<AstNode> children() { return List.of(); }
    }

    /** 식별자 참조: x, count. */
    record Identifier(Range range, String name) implements Expression {
        @Override public List<AstNode> children() { return List.of(); }
    }

    /** 이항 연산: left op right. op 는 "+", "==", "&&" 등 문자열. */
    record Binary(Range range, Expression left, String op, Expression right) implements Expression {
        @Override public List<AstNode> children() { return List.of(left, right); }
    }

    /** 단항 연산: op operand. (!x, -x) */
    record Unary(Range range, String op, Expression operand) implements Expression {
        @Override public List<AstNode> children() { return List.of(operand); }
    }

    /** 함수/메서드 호출: callee(args...). */
    record Call(Range range, Expression callee, List<Expression> arguments) implements Expression {
        @Override public List<AstNode> children() {
            List<AstNode> kids = new java.util.ArrayList<>();
            kids.add(callee);
            kids.addAll(arguments);
            return kids;
        }
    }

    /** 멤버 접근: target.name. */
    record Member(Range range, Expression target, String name) implements Expression {
        @Override public List<AstNode> children() { return List.of(target); }
    }

    /** 에러 복구용 불완전 표현식(예: "if (x ==" 의 빈 우변). */
    record Error(Range range) implements Expression {
        @Override public List<AstNode> children() { return List.of(); }
    }
}
```

**`src/main/java/ide/parser/ast/Statement.java`**

```java
package ide.parser.ast;

import ide.source.Range;

import java.util.ArrayList;
import java.util.List;

/**
 * 문장/선언 노드. 동작을 수행하거나 무언가를 선언하는 구문.
 *
 * <p>toy subset: 지역변수 선언, 할당, 표현식 문장, if/while, return, 블록, 클래스/메서드 선언,
 * 에러 복구 노드. (제네릭/switch/try 등은 학습 범위 밖 — 주석.)
 */
public sealed interface Statement extends AstNode
        permits Statement.VarDecl, Statement.Assign, Statement.ExpressionStmt,
                Statement.If, Statement.While, Statement.Return, Statement.Block,
                Statement.ClassDecl, Statement.MethodDecl, Statement.Error {

    /** 메서드 파라미터(노드 계층 밖의 보조 record). */
    record Param(TypeNode type, String name) {}

    /** 지역변수 선언: T name = init;  (init 은 nullable) */
    record VarDecl(Range range, TypeNode declaredType, String name, Expression initializer)
            implements Statement {
        @Override public List<AstNode> children() {
            List<AstNode> kids = new ArrayList<>();
            kids.add(declaredType);
            if (initializer != null) kids.add(initializer);
            return kids;
        }
    }

    /** 할당: name = value; */
    record Assign(Range range, String name, Expression value) implements Statement {
        @Override public List<AstNode> children() { return List.of(value); }
    }

    /** 표현식 문장: expr; (예: 메서드 호출) */
    record ExpressionStmt(Range range, Expression expr) implements Statement {
        @Override public List<AstNode> children() { return List.of(expr); }
    }

    /** if (cond) then [else]. elseBlock 은 nullable. */
    record If(Range range, Expression cond, Block thenBlock, Block elseBlock) implements Statement {
        @Override public List<AstNode> children() {
            List<AstNode> kids = new ArrayList<>();
            kids.add(cond);
            kids.add(thenBlock);
            if (elseBlock != null) kids.add(elseBlock);
            return kids;
        }
    }

    /** while (cond) body. */
    record While(Range range, Expression cond, Block body) implements Statement {
        @Override public List<AstNode> children() { return List.of(cond, body); }
    }

    /** return value;  (value nullable) */
    record Return(Range range, Expression value) implements Statement {
        @Override public List<AstNode> children() {
            return value == null ? List.of() : List.of(value);
        }
    }

    /** { 문장들 } */
    record Block(Range range, List<Statement> statements) implements Statement {
        @Override public List<AstNode> children() { return List.copyOf(statements); }
    }

    /** class Name { members } — members 는 필드(VarDecl)/메서드(MethodDecl). */
    record ClassDecl(Range range, List<String> modifiers, String name, List<Statement> members)
            implements Statement {
        @Override public List<AstNode> children() { return List.copyOf(members); }
    }

    /** 메서드 선언: modifiers returnType name(params) body. body 는 인터페이스 추상메서드면 null. */
    record MethodDecl(Range range, List<String> modifiers, TypeNode returnType, String name,
                      List<Param> params, Block body) implements Statement {
        @Override public List<AstNode> children() {
            return body == null ? List.of() : List.of(body);
        }
    }

    /** 에러 복구용 불완전 문장. */
    record Error(Range range) implements Statement {
        @Override public List<AstNode> children() { return List.of(); }
    }
}
```

**`src/main/java/ide/parser/ast/TypeNode.java`**

```java
package ide.parser.ast;

import ide.source.Range;

import java.util.List;

/**
 * 타입 표현: int, String, List&lt;String&gt;, int[][].
 *
 * <p>Java 의 정적 타입 시스템 때문에 타입도 AST 노드로 다룬다(Python 과의 큰 차이).
 * 제네릭 인자(typeArguments)와 배열 차원(arrayDimensions)을 함께 보관한다.
 */
public record TypeNode(Range range, String name, List<TypeNode> typeArguments, int arrayDimensions)
        implements AstNode {

    /** 제네릭/배열 없는 단순 타입 생성 헬퍼. */
    public static TypeNode simple(Range range, String name) {
        return new TypeNode(range, name, List.of(), 0);
    }

    @Override
    public List<AstNode> children() {
        return List.copyOf(typeArguments);
    }
}
```

**`src/main/java/ide/parser/ast/AstWalker.java`**

```java
package ide.parser.ast;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

/**
 * AST 범용 순회기. children() 만으로 전위(pre-order) 깊이우선 순회를 제공한다.
 *
 * <p>왜 범용 순회가 유용한가: 분석기/하이라이터/정의이동이 "모든 노드를 한 번씩 방문"하는
 * 공통 패턴을 반복 구현하지 않아도 된다.
 */
public final class AstWalker {

    private AstWalker() {}

    /** 전위 순회하며 각 노드에 action 적용. */
    public static void walk(AstNode root, Consumer<AstNode> action) {
        action.accept(root);
        for (AstNode child : root.children()) {
            walk(child, action);
        }
    }

    /** 전위 순서로 모든 노드를 리스트로 수집. */
    public static List<AstNode> preOrder(AstNode root) {
        List<AstNode> out = new ArrayList<>();
        walk(root, out::add);
        return out;
    }
}
```

**`src/main/java/ide/parser/ast/AstPrinter.java`**

```java
package ide.parser.ast;

import java.util.stream.Collectors;

/**
 * AST 를 S-식(S-expression) 문자열로 출력하는 visitor (README M3 "AST 시각화").
 *
 * <p>sealed 타입 + switch 패턴 매칭으로 노드 종류별 분기. 이 방식이 IDE 분석 코드의 전형이다.
 * 예) {@code 1 + 2} → {@code (+ 1 2)}.
 */
public final class AstPrinter {

    private AstPrinter() {}

    public static String toSExpr(AstNode node) {
        return switch (node) {
            case Expression.Literal lit -> lit.value();
            case Expression.Identifier id -> id.name();
            case Expression.Binary b ->
                    "(" + b.op() + " " + toSExpr(b.left()) + " " + toSExpr(b.right()) + ")";
            case Expression.Unary u -> "(" + u.op() + " " + toSExpr(u.operand()) + ")";
            case Expression.Member m -> "(. " + toSExpr(m.target()) + " " + m.name() + ")";
            case Expression.Call c -> "(call " + toSExpr(c.callee())
                    + c.arguments().stream().map(a -> " " + toSExpr(a)).collect(Collectors.joining())
                    + ")";
            case Expression.Error e -> "<error>";
            // 문장/타입 노드: children() 기반 일반 출력. (필요 시 Phase 8에서 케이스 추가.)
            default -> genericSExpr(node);
        };
    }

    private static String genericSExpr(AstNode node) {
        String label = node.getClass().getSimpleName().toLowerCase();
        if (node.children().isEmpty()) {
            return "(" + label + ")";
        }
        return "(" + label
                + node.children().stream().map(c -> " " + toSExpr(c)).collect(Collectors.joining())
                + ")";
    }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
