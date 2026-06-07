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
