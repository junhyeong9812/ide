"""IDE 세션: 편집 버퍼 + 분석 결과 오케스트레이션. Java IdeSession 과 미러링.

compiler 레이어(lexer/parser/analyzer)와 IDE 레이어(features)를 잇는 지점.
edit() 로 버퍼를 바꾸고 reanalyze() 가 현재 버퍼 전체를 실제로 다시 분석한다(placeholder 아님).
증분 분석/디바운싱은 확장 포인트(주석).
"""

from __future__ import annotations

from dataclasses import dataclass

from ide.analyzer.scope_analyzer import SemanticAnalyzer
from ide.diagnostic import Diagnostic, DiagnosticCollector
from ide.features.autocomplete import Completion
from ide.features.goto_definition import GotoDefinition
from ide.features.highlighter import Highlighter, HighlightSpan
from ide.features.symbol_index import SymbolIndex
from ide.lexer.lexer import Lexer
from ide.lexer.token import Token
from ide.parser import ast_nodes as ast
from ide.parser.parser import Parser
from ide.source import Range, SourceText


@dataclass(frozen=True)
class IdeAnalysis:
    """소스 한 버전에 대한 모든 IDE 산출물 스냅샷."""

    tokens: list[Token]
    program: list[ast.Statement]
    diagnostics: list[Diagnostic]
    highlights: list[HighlightSpan]
    symbols: SymbolIndex


class IdeSession:
    def __init__(self, source: str) -> None:
        self._source = SourceText(source)
        self._analysis: IdeAnalysis | None = None
        self.reanalyze()

    def open(self, text: str) -> None:
        self._source = SourceText(text)
        self.reanalyze()

    def edit(self, new_text: str) -> None:
        """버퍼 통째 교체(편집 반영). 실무는 증분 변경(주석)."""
        self._source = SourceText(new_text)
        self.reanalyze()

    def reanalyze(self) -> None:
        """현재 버퍼를 실제로 다시 분석(lex -> parse -> analyze -> features)."""
        tokens = Lexer(self._source).tokenize()
        parser = Parser(self._source)
        program = parser.parse_program()
        result = SemanticAnalyzer().analyze(program)

        merged = DiagnosticCollector()
        for d in parser.diagnostics.diagnostics():
            merged.report(d)
        for d in result.diagnostics:
            merged.report(d)

        highlights = Highlighter().highlight(self._source)
        symbols = SymbolIndex(result.root_scope)
        self._analysis = IdeAnalysis(tokens, program, merged.diagnostics(), highlights, symbols)

    def analysis(self) -> IdeAnalysis:
        assert self._analysis is not None
        return self._analysis

    def tokens(self) -> list[Token]:
        return self.analysis().tokens

    def diagnostics(self) -> list[Diagnostic]:
        return self.analysis().diagnostics

    def highlights(self) -> list[HighlightSpan]:
        return self.analysis().highlights

    def text(self) -> str:
        return self._source.content

    def completions_at(self, offset: int) -> list[str]:
        return Completion().completions_at(self._source.content, offset)

    def definition_at(self, offset: int) -> Range | None:
        return GotoDefinition().definition_at(self._source.content, offset)
