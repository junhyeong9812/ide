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
