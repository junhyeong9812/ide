# java Phase 07 — 파서 표현식 (Pratt 우선순위)

> **honest slice**: `1 + 2 * 3` 이 우선순위를 반영한 트리 `(+ 1 (* 2 3))` 로 파싱된다.

> 참고: 아래 `Parser.java` 는 Phase 8(문장/선언 + 에러복구)까지 포함한 **최종본**이다. 지금 전부 작성해도 Phase 7 테스트는 통과하며, Phase 8에서는 테스트만 추가한다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`src/test/java/ide/parser/ParserExpressionTest.java`**

```java
package ide.parser;

import ide.parser.ast.AstPrinter;
import ide.parser.ast.Expression;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Phase 7 — 표현식 파서(Pratt 우선순위)의 honest slice 검증.
 * honest slice: 연산자 우선순위/결합이 실제 트리 모양으로 반영된다.
 */
class ParserExpressionTest {

    private String parse(String src) {
        Expression e = new Parser(src).parseExpression();
        return AstPrinter.toSExpr(e);
    }

    @Test
    void multiplicationBindsTighterThanAddition() {
        assertEquals("(+ 1 (* 2 3))", parse("1 + 2 * 3"));
    }

    @Test
    void leftAssociativity() {
        assertEquals("(+ (* 1 2) 3)", parse("1 * 2 + 3"));
    }

    @Test
    void comparisonAndLogical() {
        // && 보다 == 가 더 단단히 묶인다.
        assertEquals("(&& (== a b) c)", parse("a == b && c"));
    }

    @Test
    void groupingOverridesPrecedence() {
        assertEquals("(* (+ 1 2) 3)", parse("(1 + 2) * 3"));
    }

    @Test
    void unaryAndCallAndMember() {
        assertEquals("(- x)", parse("-x"));
        assertEquals("(call (. obj f) 1)", parse("obj.f(1)"));
    }
}
```

## 2. Green — 구현 추가

**`src/main/java/ide/parser/Precedence.java`**

```java
package ide.parser;

import ide.lexer.TokenType;

import java.util.Map;

/**
 * 이항 연산자 우선순위 표. 숫자가 클수록 더 단단히 묶인다(높은 우선순위).
 *
 * <p>Pratt 파싱(precedence climbing)의 핵심 입력. 예) {@code 1 + 2 * 3} 에서 {@code *}(6) 가
 * {@code +}(5) 보다 높으므로 {@code 2 * 3} 이 먼저 묶인다.
 */
public final class Precedence {

    private Precedence() {}

    public static final int NONE = 0;

    private static final Map<TokenType, Integer> BINARY = Map.ofEntries(
            Map.entry(TokenType.OR, 1),
            Map.entry(TokenType.AND, 2),
            Map.entry(TokenType.EQ, 3),
            Map.entry(TokenType.NEQ, 3),
            Map.entry(TokenType.LT, 4),
            Map.entry(TokenType.GT, 4),
            Map.entry(TokenType.LE, 4),
            Map.entry(TokenType.GE, 4),
            Map.entry(TokenType.PLUS, 5),
            Map.entry(TokenType.MINUS, 5),
            Map.entry(TokenType.STAR, 6),
            Map.entry(TokenType.SLASH, 6),
            Map.entry(TokenType.PERCENT, 6)
    );

    /** 이항 연산자면 우선순위, 아니면 NONE(0). */
    public static int of(TokenType type) {
        return BINARY.getOrDefault(type, NONE);
    }

    public static boolean isBinaryOperator(TokenType type) {
        return BINARY.containsKey(type);
    }
}
```

**`src/main/java/ide/parser/Parser.java`**

```java
package ide.parser;

import ide.diagnostic.Diagnostic;
import ide.diagnostic.DiagnosticCollector;
import ide.diagnostic.Severity;
import ide.lexer.Lexer;
import ide.lexer.Token;
import ide.lexer.TokenType;
import ide.parser.ast.Expression;
import ide.parser.ast.Expression.Binary;
import ide.parser.ast.Expression.Call;
import ide.parser.ast.Expression.Identifier;
import ide.parser.ast.Expression.Literal;
import ide.parser.ast.Expression.LiteralKind;
import ide.parser.ast.Expression.Member;
import ide.parser.ast.Expression.Unary;
import ide.parser.ast.Statement;
import ide.parser.ast.Statement.Assign;
import ide.parser.ast.Statement.Block;
import ide.parser.ast.Statement.ClassDecl;
import ide.parser.ast.Statement.ExpressionStmt;
import ide.parser.ast.Statement.MethodDecl;
import ide.parser.ast.Statement.Param;
import ide.parser.ast.Statement.Return;
import ide.parser.ast.Statement.VarDecl;
import ide.parser.ast.TypeNode;
import ide.source.Position;
import ide.source.Range;
import ide.source.SourceText;

import java.util.Set;

import java.util.ArrayList;
import java.util.List;

/**
 * 재귀 하강 + Pratt 파서.
 *
 * <p>Phase 7: 표현식(우선순위/단항/호출/멤버/그룹).
 * <p>Phase 8: 문장/선언 + 에러 복구를 같은 클래스에 추가한다.
 *
 * <p>입력 토큰 스트림에서 트리비아(주석)는 제거한 뒤 다룬다 — 파서는 의미 있는 토큰만 본다.
 */
public final class Parser {

    private final List<Token> tokens;
    private final DiagnosticCollector diagnostics = new DiagnosticCollector();
    private int pos = 0;

    public Parser(SourceText source) {
        this.tokens = new Lexer(source).tokenize().stream()
                .filter(t -> !t.isTrivia())
                .toList();
    }

    public Parser(String text) {
        this(new SourceText(text));
    }

    public DiagnosticCollector diagnostics() {
        return diagnostics;
    }

    // === 표현식 (Phase 7) ====================================================

    /** 외부 진입점: 하나의 표현식을 파싱. */
    public Expression parseExpression() {
        return expression();
    }

    private Expression expression() {
        return parsePrecedence(1);
    }

    /**
     * Pratt 파싱. minPrec 이상인 이항 연산자만 이 레벨에서 묶는다.
     * 좌결합을 위해 오른쪽은 prec+1 로 재귀한다.
     */
    private Expression parsePrecedence(int minPrec) {
        Expression left = unary();
        while (!atEnd()) {
            TokenType t = peek().type();
            if (!Precedence.isBinaryOperator(t)) {
                break;
            }
            int prec = Precedence.of(t);
            if (prec < minPrec) {
                break;
            }
            Token op = advance();
            Expression right = parsePrecedence(prec + 1);
            left = new Binary(span(left.range(), right.range()), left, op.text(), right);
        }
        return left;
    }

    /** 전위 단항: !x, -x. 없으면 postfix 로. */
    private Expression unary() {
        if (check(TokenType.NOT) || check(TokenType.MINUS)) {
            Token op = advance();
            Expression operand = unary();
            return new Unary(span(op.range(), operand.range()), op.text(), operand);
        }
        return postfix();
    }

    /** 후위: 기본식 뒤에 .member 또는 (args) 가 이어질 수 있다. */
    private Expression postfix() {
        Expression expr = primary();
        while (true) {
            if (check(TokenType.DOT)) {
                advance();
                Token name = expect(TokenType.IDENTIFIER);
                expr = new Member(span(expr.range(), name.range()), expr, name.text());
            } else if (check(TokenType.LPAREN)) {
                advance();
                List<Expression> args = arguments();
                Token close = expect(TokenType.RPAREN);
                expr = new Call(span(expr.range(), close.range()), expr, args);
            } else {
                return expr;
            }
        }
    }

    private List<Expression> arguments() {
        List<Expression> args = new ArrayList<>();
        if (!check(TokenType.RPAREN)) {
            do {
                args.add(expression());
            } while (matchComma());
        }
        return args;
    }

    private boolean matchComma() {
        if (check(TokenType.COMMA)) {
            advance();
            return true;
        }
        return false;
    }

    /** 기본식: 리터럴, 식별자, 괄호 그룹. */
    private Expression primary() {
        Token t = peek();
        switch (t.type()) {
            case NUMBER:
                advance();
                return new Literal(t.range(), LiteralKind.NUMBER, t.text());
            case STRING:
                advance();
                return new Literal(t.range(), LiteralKind.STRING, t.text());
            case IDENTIFIER:
                advance();
                return new Identifier(t.range(), t.text());
            case KEYWORD:
                advance();
                return switch (t.text()) {
                    case "true", "false" -> new Literal(t.range(), LiteralKind.BOOL, t.text());
                    case "null" -> new Literal(t.range(), LiteralKind.NULL, t.text());
                    default -> new Identifier(t.range(), t.text()); // this/super 등 단순 처리
                };
            case LPAREN:
                advance();
                Expression inner = expression();
                expect(TokenType.RPAREN);
                return inner; // 그룹은 우선순위만 바꾸므로 별도 노드 없이 안쪽을 반환
            default:
                // 에러 복구: 표현식이 와야 할 자리에 다른 토큰 → 진단 + Error 노드.
                error(t, "표현식이 필요합니다", "E_EXPR");
                return new Expression.Error(t.range());
        }
    }

    // === 문장/선언 (Phase 8) =================================================

    private static final Set<String> MODIFIERS =
            Set.of("public", "private", "protected", "static", "final", "abstract");
    private static final Set<String> PRIMITIVE_TYPES =
            Set.of("void", "int", "long", "double", "float", "boolean", "char", "byte", "short", "var");

    /** 최상위 프로그램: 클래스 선언들의 나열. */
    public Block parseProgram() {
        Token first = peek();
        List<Statement> members = new ArrayList<>();
        while (!atEnd()) {
            members.add(declaration());
        }
        return new Block(span(first.range(), peek().range()), members);
    }

    /** 테스트/REPL 용: 메서드 본문처럼 문장들의 나열을 파싱. */
    public Block parseStatements() {
        Token first = peek();
        List<Statement> stmts = new ArrayList<>();
        while (!atEnd()) {
            stmts.add(statement());
        }
        return new Block(span(first.range(), peek().range()), stmts);
    }

    /** 선언(수식어 + class | 타입 선언). 클래스 본문 멤버에도 재사용. */
    private Statement declaration() {
        List<String> modifiers = modifiers();
        if (checkKeyword("class")) {
            return classDeclaration(modifiers);
        }
        return typedDeclaration(modifiers);
    }

    private List<String> modifiers() {
        List<String> mods = new ArrayList<>();
        while (check(TokenType.KEYWORD) && MODIFIERS.contains(peek().text())) {
            mods.add(advance().text());
        }
        return mods;
    }

    /** class Name { members } */
    private Statement classDeclaration(List<String> modifiers) {
        Token kw = advance(); // 'class'
        Token name = expect(TokenType.IDENTIFIER);
        expect(TokenType.LBRACE);
        List<Statement> members = new ArrayList<>();
        while (!check(TokenType.RBRACE) && !atEnd()) {
            int before = pos;
            members.add(declaration());
            if (pos == before) {
                advance(); // 진행 보장(무한루프 방지)
            }
        }
        Token close = expect(TokenType.RBRACE);
        return new ClassDecl(span(kw.range(), close.range()), modifiers, name.text(), members);
    }

    /** 타입으로 시작하는 선언: 메서드(괄호) 또는 변수/필드. */
    private Statement typedDeclaration(List<String> modifiers) {
        TypeNode type = typeRef();
        Token name = expect(TokenType.IDENTIFIER);
        if (check(TokenType.LPAREN)) {
            return methodRest(modifiers, type, name);
        }
        return varRest(modifiers, type, name);
    }

    private Statement methodRest(List<String> modifiers, TypeNode type, Token name) {
        expect(TokenType.LPAREN);
        List<Param> params = parameters();
        expect(TokenType.RPAREN);
        Block body = block();
        return new MethodDecl(span(type.range(), body.range()), modifiers, type, name.text(),
                params, body);
    }

    private List<Param> parameters() {
        List<Param> params = new ArrayList<>();
        if (!check(TokenType.RPAREN)) {
            do {
                TypeNode t = typeRef();
                Token pname = expect(TokenType.IDENTIFIER);
                params.add(new Param(t, pname.text()));
            } while (matchComma());
        }
        return params;
    }

    private Statement varRest(List<String> modifiers, TypeNode type, Token name) {
        Expression init = null;
        if (check(TokenType.ASSIGN)) {
            advance();
            init = expression();
        }
        Token semi = expect(TokenType.SEMICOLON);
        return new VarDecl(span(type.range(), semi.range()), type, name.text(), init);
    }

    /** 타입 참조: name [&lt; args &gt;] [ [] ... ]. */
    private TypeNode typeRef() {
        Token nameTok = advance(); // KEYWORD(primitive) 또는 IDENTIFIER
        List<TypeNode> args = new ArrayList<>();
        if (check(TokenType.LT)) {
            advance();
            do {
                args.add(typeRef());
            } while (matchComma());
            expect(TokenType.GT);
        }
        int dims = 0;
        Range end = nameTok.range();
        while (check(TokenType.LBRACKET)) {
            advance();
            end = expect(TokenType.RBRACKET).range();
            dims++;
        }
        return new TypeNode(span(nameTok.range(), end), nameTok.text(), args, dims);
    }

    /** 본문 블록 { 문장들 }. */
    private Block block() {
        Token open = expect(TokenType.LBRACE);
        List<Statement> stmts = new ArrayList<>();
        while (!check(TokenType.RBRACE) && !atEnd()) {
            int before = pos;
            stmts.add(statement());
            if (pos == before) {
                advance();
            }
        }
        Token close = expect(TokenType.RBRACE);
        return new Block(span(open.range(), close.range()), stmts);
    }

    /** 한 문장. */
    private Statement statement() {
        if (check(TokenType.LBRACE)) {
            return block();
        }
        if (check(TokenType.KEYWORD)) {
            String kw = peek().text();
            switch (kw) {
                case "if": return ifStatement();
                case "while": return whileStatement();
                case "return": return returnStatement();
                default:
                    if (MODIFIERS.contains(kw) || kw.equals("class") || PRIMITIVE_TYPES.contains(kw)) {
                        return declaration();
                    }
                    return expressionStatement();
            }
        }
        if (check(TokenType.IDENTIFIER)) {
            // Type name -> 변수 선언, name = -> 할당, 그 외 -> 표현식 문장
            if (peekAt(1).type() == TokenType.IDENTIFIER) {
                return typedDeclaration(List.of());
            }
            if (peekAt(1).type() == TokenType.ASSIGN) {
                return assignment();
            }
            return expressionStatement();
        }
        return errorRecover("문장을 시작할 수 없는 토큰: " + peek());
    }

    private Statement ifStatement() {
        Token kw = advance(); // if
        expect(TokenType.LPAREN);
        Expression cond = expression();
        expect(TokenType.RPAREN);
        Block thenB = block();
        Block elseB = null;
        if (checkKeyword("else")) {
            advance();
            elseB = block();
        }
        Range end = (elseB != null) ? elseB.range() : thenB.range();
        return new Statement.If(span(kw.range(), end), cond, thenB, elseB);
    }

    private Statement whileStatement() {
        Token kw = advance(); // while
        expect(TokenType.LPAREN);
        Expression cond = expression();
        expect(TokenType.RPAREN);
        Block body = block();
        return new Statement.While(span(kw.range(), body.range()), cond, body);
    }

    private Statement returnStatement() {
        Token kw = advance(); // return
        Expression value = check(TokenType.SEMICOLON) ? null : expression();
        Token semi = expect(TokenType.SEMICOLON);
        return new Return(span(kw.range(), semi.range()), value);
    }

    private Statement assignment() {
        Token name = advance(); // IDENTIFIER
        advance(); // '='
        Expression value = expression();
        Token semi = expect(TokenType.SEMICOLON);
        return new Assign(span(name.range(), semi.range()), name.text(), value);
    }

    private Statement expressionStatement() {
        Expression expr = expression();
        Token semi = expect(TokenType.SEMICOLON);
        return new ExpressionStmt(span(expr.range(), semi.range()), expr);
    }

    /**
     * 에러 복구: 진단 보고 후 동기화. Java 정책 = 다음 ';' 또는 '}' 까지 건너뛴다.
     * 중간에 멈춰도 다음 문장이 정상 파싱되도록 보장한다(IDE 핵심).
     */
    private Statement errorRecover(String message) {
        Token at = peek();
        error(at, message, "E_PARSE");
        synchronize();
        return new Statement.Error(at.range());
    }

    private void synchronize() {
        while (!atEnd()) {
            TokenType t = peek().type();
            if (t == TokenType.SEMICOLON) {
                advance(); // ';' 까지 소비
                return;
            }
            if (t == TokenType.RBRACE) {
                return; // '}' 앞에서 멈춤(블록 호출자가 처리)
            }
            advance();
        }
    }

    // === 토큰 커서 유틸 ======================================================

    private Token peek() {
        return tokens.get(pos);
    }

    private Token advance() {
        Token t = tokens.get(pos);
        if (pos < tokens.size() - 1) {
            pos++;
        }
        return t;
    }

    private Token peekAt(int offset) {
        int i = Math.min(pos + offset, tokens.size() - 1);
        return tokens.get(i);
    }

    private boolean check(TokenType type) {
        return peek().type() == type;
    }

    private boolean checkKeyword(String kw) {
        return check(TokenType.KEYWORD) && peek().text().equals(kw);
    }

    private boolean atEnd() {
        return peek().type() == TokenType.EOF;
    }

    /** 기대 토큰을 소비. 없으면 진단 보고 후 현재 토큰을 그대로 반환(소비하지 않음). */
    private Token expect(TokenType type) {
        if (check(type)) {
            return advance();
        }
        error(peek(), "기대한 토큰 " + type + " 대신 " + peek() + " 발견", "E_EXPECT");
        return peek();
    }

    private void error(Token at, String message, String code) {
        diagnostics.report(new Diagnostic(Severity.ERROR, message, at.range(), code));
    }

    /** 두 range 를 잇는 구간 [a.start, b.end). */
    private Range span(Range a, Range b) {
        Position start = a.start();
        Position end = b.end();
        return new Range(start, end);
    }
}
```

## 3. Gate — 검증

```bash
./gradlew test
```

기대: 해당 페이즈 테스트 PASSED.
