"""Phase 0 — 빌드/테스트 하네스가 살아있는지 확인하는 smoke test.

이 테스트가 green이면 Python 3.12 + pytest 파이프라인이 동작한다는 뜻.
"""


def test_harness_works():
    assert 2 + 2 == 4
