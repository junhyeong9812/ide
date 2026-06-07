"""자동완성(IDE 레이어). Java Completion 과 미러링.

honest slice: 실제 분석 결과의 심볼을 prefix 로 필터(불완전 코드에서도 동작).
"""

from __future__ import annotations

from ide.analyzer.scope_analyzer import SemanticAnalyzer
from ide.features.symbol_index import SymbolIndex
from ide.parser.parser import Parser


class Completion:
    def completions_at(self, source: str, offset: int) -> list[str]:
        prefix = self._prefix_before(source, offset)
        # 깨진 코드여도 파싱/분석 진행(에러 복구 덕분).
        result = SemanticAnalyzer().analyze(Parser(source).parse_program())
        return SymbolIndex(result.root_scope).names_with_prefix(prefix)

    @staticmethod
    def _prefix_before(source: str, offset: int) -> str:
        i = min(offset, len(source))
        while i > 0 and (source[i - 1].isalnum() or source[i - 1] == "_"):
            i -= 1
        return source[i:min(offset, len(source))]
