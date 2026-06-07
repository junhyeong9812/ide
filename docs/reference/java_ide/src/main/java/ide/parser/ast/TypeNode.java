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
