# python Phase 13 — 통합 IdeSession

> **honest slice**: 작은 프로그램이 full 파이프라인을 통과하고 edit 후 실제 reanalyze 된다.

## 1. Red — 테스트 먼저 작성

아래 테스트를 먼저 작성한다. 구현 전에는 컴파일 실패 또는 실패(red)한다.

**`tests/test_session.py`**

```python
"""Phase 13 — 통합 IdeSession 의 honest slice 검증. Java 와 미러링.

honest slice: 하나의 작은 프로그램이 full 파이프라인(토큰+AST+진단+하이라이트+완성+정의이동)을
실제로 통과하고, edit 후 reanalyze 가 진짜로 다시 분석한다.
"""

from ide.lexer.token_types import TokenType
from ide.session import IdeSession

SRC = "count = 1\ntotal = count\ntot"


def test_end_to_end_pipeline():
    s = IdeSession(SRC)

    # 토큰: 마지막은 EOF
    assert s.tokens()[-1].type is TokenType.EOF

    # AST: 최소 2개 문장
    assert len(s.analysis().program) >= 2

    # 진단: 마지막 줄 'tot' 미정의 → 비어있지 않음
    assert len(s.diagnostics()) >= 1

    # 하이라이트: 스팬 생성됨
    assert len(s.highlights()) > 0

    # 자동완성: prefix 'tot' → 'total'
    assert "total" in s.completions_at(len(SRC))

    # 정의이동: 2번째 줄의 count 참조 → 1번째 줄 정의(offset 0)
    rng = s.definition_at(SRC.index("count", 5))
    assert rng is not None
    assert rng.start.offset == 0


def test_reanalyze_after_edit_is_real():
    s = IdeSession(SRC)
    assert len(s.diagnostics()) >= 1
    s.edit("total = 1\n")
    assert s.diagnostics() == []


def test_diagnostic_range_matches_identifier():
    # codex B5 false-green 차단: 진단 range 가 실제 미정의 식별자 구간을 가리킨다.
    from ide.source import SourceText
    s = IdeSession("foo\n")
    d = s.diagnostics()[0]
    assert SourceText("foo\n").slice(d.range) == "foo"


def test_diagnostics_merge_parser_and_semantic():
    s = IdeSession("@ @\nfoo\n")
    assert len(s.diagnostics()) >= 1
```

## 2. Green — 구현 추가

**`ide/session.py`**

```python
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
```

## 3. Gate — 검증

```bash
python -m pytest
```

기대: 해당 페이즈 테스트 passed.
