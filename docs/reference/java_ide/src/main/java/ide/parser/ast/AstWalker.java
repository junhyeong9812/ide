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
