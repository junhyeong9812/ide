"""정의로 이동(IDE 레이어). Java GotoDefinition 과 미러링.

honest slice: 커서 토큰 -> 이름 -> 심볼 정의 Range. 없으면 None.
"""

from __future__ import annotations

from ide.analyzer.scope_analyzer import SemanticAnalyzer
from ide.features.symbol_index import SymbolIndex
from ide.lexer.lexer import Lexer
from ide.lexer.token_types import TokenType
from ide.parser.parser import Parser
from ide.source import Range, SourceText


class GotoDefinition:
    def definition_at(self, source: str, offset: int) -> Range | None:
        text = SourceText(source)

        # 1) 커서가 놓인 식별자 토큰 찾기.
        target = None
        for t in Lexer(text).tokenize():
            if t.type is TokenType.IDENTIFIER and t.range.contains(offset):
                target = t
                break
        if target is None:
            return None

        # 2) 분석 후 심볼 인덱스에서 정의 찾기.
        result = SemanticAnalyzer().analyze(Parser(text).parse_program())
        symbol = SymbolIndex(result.root_scope).lookup(target.text)
        return symbol.defined_at if symbol is not None else None
