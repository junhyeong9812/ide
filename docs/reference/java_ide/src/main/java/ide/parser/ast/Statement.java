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
