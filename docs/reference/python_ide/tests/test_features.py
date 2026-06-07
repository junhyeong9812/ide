"""Phase 12 — 자동완성 + 정의이동의 honest slice 검증. Java 와 미러링.

honest slice: 심볼 인덱스에서 prefix 로 완성 후보를 내고, 참조→정의 위치를 실제로 돌려준다.
깨진/불완전 코드에서도 동작해야 한다.
"""

from ide.features.autocomplete import Completion
from ide.features.goto_definition import GotoDefinition


def test_local_variable_completion_by_prefix():
    # 마지막 줄 'co' 는 불완전 코드 — 그래도 완성이 동작해야 한다.
    src = "count = 1\ntotal = 2\nco"
    comps = Completion().completions_at(src, len(src))
    assert "count" in comps
    assert "total" not in comps


def test_completion_empty_prefix_returns_all():
    src = "a = 1\nb = 2\n"
    comps = Completion().completions_at(src, len(src))
    assert "a" in comps
    assert "b" in comps


def test_goto_definition_returns_declaration_range():
    src = "x = 1\nx = x"
    ref_offset = src.index("x = x")  # 2번째 줄의 참조 x
    rng = GotoDefinition().definition_at(src, ref_offset)
    assert rng is not None
    assert rng.start.offset == 0  # 선언은 offset 0 에서 시작


def test_goto_on_non_identifier_is_none():
    # '=' 위치(offset 2)는 식별자가 아니므로 정의 없음.
    assert GotoDefinition().definition_at("x = 1", 2) is None
