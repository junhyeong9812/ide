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
