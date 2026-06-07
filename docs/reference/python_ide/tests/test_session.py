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
